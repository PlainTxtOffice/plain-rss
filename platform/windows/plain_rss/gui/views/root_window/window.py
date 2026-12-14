"""Coordinate Windows library navigation, background refresh and reading."""

from __future__ import annotations

import sqlite3
from dataclasses import replace
from functools import partial
from pathlib import Path
from time import time
from typing import TYPE_CHECKING, override

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QAction, QCloseEvent, QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QInputDialog,
    QMainWindow,
    QMessageBox,
)

from plain_rss.domains.feeds.addresses import subscription_address, web_address
from plain_rss.domains.feeds.rss import Subscription
from plain_rss.gui.about import PRIVACY_URL
from plain_rss.gui.events.subscription_refresh import SubscriptionRefresh
from plain_rss.gui.views.root_window.layout import ReadingWorkspace
from plain_rss.gui.views.root_window.library_dialogs import (
    LibraryDialogs,
    confirm,
)
from plain_rss.gui.views.root_window.menus import ReaderMenus
from plain_rss.gui.views.root_window.panes.articles import ArticleListPane
from plain_rss.gui.views.root_window.panes.preview import ArticlePreviewPane
from plain_rss.gui.views.root_window.panes.subscriptions import (
    SubscriptionListPane,
)
from plain_rss.gui.views.root_window.theme import apply_appearance
from plain_rss.gui.views.settings.settings_dialog import SettingsDialog

if TYPE_CHECKING:
    from collections.abc import Callable

    from plain_rss.config.settings import ReaderSettings, SettingsRepository
    from plain_rss.domains.feeds.opml import ImportResult
    from plain_rss.domains.feeds.rss import (
        FeedEntry,
        FeedFetcher,
        SubscriptionRepository,
    )
    from plain_rss.domains.library.reader import Library

AUTO_REFRESH_SECONDS = 15 * 60
AUTO_REFRESH_RETRY_SECONDS = 60


class RootWindow(QMainWindow):
    """Keep window state separate from the transactional reader library."""

    def __init__(
        self,
        subscription_repository: SubscriptionRepository,
        settings_repository: SettingsRepository,
        feed_service: FeedFetcher,
        library: Library,
    ) -> None:
        """Open the three-pane workspace on the saved offline library."""
        super().__init__()
        self._subscription_repository = subscription_repository
        self._settings_repository = settings_repository
        self.library = library
        self.dialogs = LibraryDialogs(self, library)
        self._settings = settings_repository.load()
        apply_appearance(self._settings.appearance)
        self.downloads = SubscriptionRefresh(library, feed_service, self)
        self.downloads.retention = self._settings.retention
        self.downloads.started.connect(self._started)
        self.downloads.updated.connect(self._updated)
        self.downloads.finished.connect(self._finished)
        self._import_result: ImportResult | None = None
        self._close_requested = False
        self._auto_refresh_started = 0
        self._auto_refresh_attempted = 0
        self._entry: FeedEntry | None = None
        self._settings_save_timer = QTimer(self)
        self._settings_save_timer.setSingleShot(True)
        self._settings_save_timer.timeout.connect(self._save_layout)
        self.setWindowTitle("PlainRSS")
        self.resize(1220, 760)
        self._subscriptions_pane = SubscriptionListPane()
        self._articles_pane = ArticleListPane(
            self._settings.article_list, self._settings.date_format
        )
        self._preview_pane = ArticlePreviewPane(self._settings.date_format)
        self.menus = ReaderMenus(self)
        self._bind_commands()
        self.workspace = ReadingWorkspace(
            self._subscriptions_pane,
            self._articles_pane,
            self._preview_pane,
            (self.menus.add, self.menus.refresh, self.menus.import_opml),
            [self.menus.toggle_read, self.menus.star, self.menus.images],
        )
        self.setCentralWidget(self.workspace)
        self._subscriptions_pane.set_collapsed(self._settings.collapsed_folders)
        self._subscriptions_pane.set_show_empty(
            self._settings.show_empty_folders
        )
        self._subscriptions_pane.currentItemChanged.connect(self._scope_changed)
        self._subscriptions_pane.feed_dropped.connect(self._feed_dropped)
        self._subscriptions_pane.collapsed_changed.connect(
            self._folders_collapsed
        )
        self._articles_pane.currentItemChanged.connect(self._select_article)
        self._articles_pane.itemClicked.connect(self._reopen_unread)
        self._articles_pane.preferences_changed.connect(self._layout_changed)
        self.workspace.search.textChanged.connect(self._scope_changed)
        self._render()
        self.statusBar().showMessage(
            "Ready"
            if self.library.feeds()
            else "Add a feed or import subscriptions from the File menu."
        )

    def _run(self, callback: Callable[[], object]) -> None:
        """Keep failed library writes visible and restore committed state."""
        try:
            callback()
        except (OSError, sqlite3.Error) as error:
            QMessageBox.warning(self, "Library operation failed", str(error))

    def _bind_commands(self) -> None:
        """Route menu and toolbar actions to their reading workflows."""
        commands: dict[QAction, Callable[[], object]] = {
            self.menus.import_opml: self._import_opml,
            self.menus.export_opml: self.dialogs.export_opml,
            self.menus.export_json: self._export_json,
            self.menus.settings: self._show_settings,
            self.menus.add: self._add_feed,
            self.menus.refresh: self.refresh_feeds,
            self.menus.rename: lambda: self._edit_feed("rename"),
            self.menus.move: lambda: self._edit_feed("move"),
            self.menus.remove: lambda: self._edit_feed("remove"),
            self.menus.new_folder: lambda: self._edit_folder("new"),
            self.menus.rename_folder: lambda: self._edit_folder("rename"),
            self.menus.remove_folder: lambda: self._edit_folder("remove"),
            self.menus.open: self._open_selected_article,
            self.menus.toggle_read: self._toggle_read,
            self.menus.star: self._toggle_star,
            self.menus.images: self._toggle_images,
            self.menus.mark_all: self._mark_visible,
            self.menus.search: self._focus_search,
            self.menus.privacy: self._privacy,
        }
        for action, callback in commands.items():
            action.triggered.connect(partial(self._run, callback))

    def _render(self, scope: str | None = None) -> None:
        """Update counts and results while preserving an open article."""
        feeds = self.library.feeds(self._settings.feed_order)
        self._subscriptions_pane.render_scopes(
            feeds,
            self.library.folders(),
            scope or self._subscriptions_pane.scope(),
        )
        scope = self._subscriptions_pane.scope()
        self.workspace.title.setText(self._subscriptions_pane.label())
        self._visible = self.library.entries(
            scope, self.workspace.search.text()
        )
        self._articles_pane.setProperty(
            "unreadFirst", self._settings.unread_first
        )
        self._articles_pane.set_entries(self._visible)
        self.workspace.show_results(len(self._visible), subscribed=bool(feeds))
        self.menus.mark_all.setEnabled(
            any(not e.is_read for e in self._visible)
        )
        for action in (self.menus.rename, self.menus.move, self.menus.remove):
            action.setEnabled(
                any(f.url == scope for f in feeds)
                and self.downloads.thread_task is None
            )
        for action in (self.menus.rename_folder, self.menus.remove_folder):
            action.setEnabled(scope.startswith("folder:"))
        if self._entry:
            self._preview_pane.display_entry(self._entry)
        else:
            self._preview_pane.clear_preview()
        self._reader_actions()

    def _folders_collapsed(self, keys: tuple[str, ...]) -> None:
        """Remember which sidebar folders are collapsed."""
        if keys != self._settings.collapsed_folders:
            self._save_settings(replace(self._settings, collapsed_folders=keys))

    def _scope_changed(self) -> None:
        """Leave the previous reader when navigating or searching."""
        self._entry = None
        self._render()

    def _reader_actions(self) -> None:
        """Reflect read, starred and image permission state in all controls."""
        e = self._entry
        for action in (self.menus.toggle_read, self.menus.star):
            action.setEnabled(e is not None)
        self.menus.open.setEnabled(bool(e and e.link))
        self.menus.images.setEnabled(bool(e and e.images))
        self.menus.toggle_read.setText(
            "Mark unread" if e and e.is_read else "Mark read"
        )
        self.menus.star.setText("Unstar" if e and e.starred else "Star")
        self.menus.images.setText(
            "Hide images"
            if self._preview_pane.images_allowed()
            else "Load images"
        )

    def _reopen_unread(self) -> None:
        """Reopen a selected article after it was explicitly marked unread."""
        entry = self._articles_pane.current_entry()
        if entry and (not self._entry or not self._entry.is_read):
            self._select_article()

    def _select_article(self) -> None:
        """Open the selected article and record the read transition."""
        entry = self._articles_pane.current_entry()
        if entry is None:
            return
        self._entry = entry
        if not entry.is_read:
            self._run(lambda: self._set_read(read=True))
        else:
            self._preview_pane.display_entry(entry)
            self._reader_actions()

    def _set_read(self, *, read: bool) -> None:
        """Save the read flag and refresh collection counts."""
        if self._entry:
            self.library.mark([self._entry], read=read)
            self._entry = replace(self._entry, is_read=read)
            self._render()

    def _toggle_read(self) -> None:
        """Toggle the open article's read flag."""
        if self._entry:
            self._set_read(read=not self._entry.is_read)

    def _toggle_star(self) -> None:
        """Toggle the open article's star."""
        if self._entry:
            self.library.mark([self._entry], star=not self._entry.starred)
            self._entry = replace(self._entry, starred=not self._entry.starred)
            self._render()

    def _mark_visible(self) -> None:
        """Mark only the articles matching the current collection and query."""
        if confirm(
            self,
            "Mark visible articles as read?",
            f"Mark the {len(self._visible)} displayed articles as read?",
        ):
            self.library.mark(self._visible, read=True)
            if self._entry in self._visible:
                self._entry = replace(self._entry, is_read=True)
            self._render()

    def _toggle_images(self) -> None:
        """Update image permission and its action label."""
        self._preview_pane.toggle_images()
        self._reader_actions()

    def backgrounded(self) -> None:
        """Revoke remote image access on leaving the application."""
        self._preview_pane.hide_images()
        self._reader_actions()

    def _open_selected_article(self) -> None:
        """Open the chosen article's source URL with the system browser."""
        entry = (
            getattr(self, "_entry", None) or self._articles_pane.current_entry()
        )
        if entry and web_address(entry.link):
            QDesktopServices.openUrl(QUrl(entry.link))

    def _add_feed(self) -> None:
        """Subscribe only after a successful feed download or discovery."""
        value, accepted = QInputDialog.getText(
            self, "Add feed", "Feed, website or YouTube address"
        )
        if accepted:
            url = subscription_address(value)
            if not url:
                QMessageBox.warning(
                    self, "Add feed", "Enter a valid feed or website address."
                )
            elif any(f.url == url for f in self.library.feeds()):
                QMessageBox.information(
                    self, "Add feed", "That feed is already subscribed."
                )
            else:
                self.downloads.start((Subscription(url, url),), adding=True)

    def _edit_feed(self, command: str) -> None:
        """Apply the selected feed operation."""
        feed = next(
            (
                f
                for f in self.library.feeds()
                if f.url == self._subscriptions_pane.scope()
            ),
            None,
        )
        if not feed:
            return
        if command == "rename":
            self.dialogs.rename(feed)
        elif command == "move":
            self.dialogs.move(feed)
        elif confirm(
            self,
            "Remove feed?",
            f"Remove {feed.title} and all its saved articles, including stars?",
        ):
            self.library.remove_feed(feed.url)
        self._entry = None
        self._render(feed.url)

    def _feed_dropped(self, url: str, folder: str) -> None:
        """File a subscription the user dragged onto a folder or group."""
        self.library.move_feed(url, folder)
        self._entry = None
        self._render(url)

    def _edit_folder(self, command: str) -> None:
        """Organize folders while preserving feeds on folder removal."""
        name = self._subscriptions_pane.scope().removeprefix("folder:")
        if command == "remove":
            if not confirm(
                self,
                "Remove folder?",
                f"Remove the folder {name}? Its feeds move to Unfiled, "
                "Podcasts or YouTube.",
            ):
                return
            self.library.remove_folder(name)
            name = ""
        else:
            name = self.dialogs.folder(name if command == "rename" else "")
        if name or command == "remove":
            self._entry = None
            self._render(f"folder:{name}" if name else "unfiled")

    def _export_json(self) -> None:
        """Retain the Windows title and URL JSON exchange format."""
        path, _filter = QFileDialog.getSaveFileName(
            self,
            "Export subscriptions",
            "subscriptions.json",
            "JSON files (*.json)",
        )
        if path:
            self._subscription_repository.write_export(
                Path(path),
                [Subscription(f.title, f.url) for f in self.library.feeds()],
            )
            self.statusBar().showMessage(f"Exported subscriptions to {path}.")

    def _import_opml(self) -> None:
        """Refresh only the subscriptions newly added from OPML."""
        self.downloads.failures.clear()
        self._import_result = self.dialogs.read_import()
        if self._import_result is not None:
            urls = {f.url for f in self._import_result.feeds}
            self._render()
            if urls:
                self.downloads.start(
                    tuple(f for f in self.library.feeds() if f.url in urls)
                )
            else:
                self._report_import()

    def _report_import(self) -> None:
        """Present separate counts for saved feeds and failed downloads."""
        result = self._import_result
        self._import_result = None
        if result is not None:
            QMessageBox.information(
                self,
                "Import complete",
                f"Added {len(result.feeds)} · Duplicates {result.duplicates} "
                f"· Invalid {result.invalid} "
                f"· Refresh failures {len(self.downloads.failures)}",
            )

    def refresh_if_stale(self) -> None:
        """Refresh on opening or returning, at most every fifteen minutes.

        - The time is saved only once a feed has loaded, so opening the app
          offline tries again on the next return instead of waiting.
        - A failed attempt is not repeated within a minute, because a desktop
          window is activated often.
        """
        if (
            not self._settings.refresh_on_open
            or self.downloads.thread_task is not None
        ):
            return
        now = int(time())
        elapsed = now - self._settings.last_auto_refresh
        since_attempt = now - self._auto_refresh_attempted
        if (
            (elapsed < 0 or elapsed >= AUTO_REFRESH_SECONDS)
            and not 0 <= since_attempt < AUTO_REFRESH_RETRY_SECONDS
            and self.library.feeds()
        ):
            self._auto_refresh_attempted = now
            self._auto_refresh_started = now
            self.refresh_feeds()

    def refresh_feeds(self) -> None:
        """Refresh all subscriptions on a background thread."""
        if self.downloads.thread_task is None:
            feeds = self.library.feeds()
            if feeds:
                self.downloads.start(tuple(feeds))

    def _started(self) -> None:
        """Display the current network operation without blocking reading."""
        self._busy(busy=True)
        self.statusBar().showMessage(
            "Finding feed…"
            if self.downloads.adding
            else "Refreshing subscriptions…"
        )

    def _busy(self, *, busy: bool) -> None:
        """Prevent conflicting feed edits while a request is in flight."""
        for action in (
            self.menus.refresh,
            self.menus.add,
            self.menus.import_opml,
        ):
            action.setEnabled(not busy)
        self._render()

    def _updated(self, url: str) -> None:
        """Refresh an open article after its feed has been committed."""
        if self._entry and self._entry.feed_url == url:
            guid = self._entry.guid
            self._entry = next(
                (e for e in self.library.entries(url, "") if e.guid == guid),
                None,
            )
        if self.downloads.adding:
            self._entry = None
        self._render(url if self.downloads.adding else None)

    def _finished(self) -> None:
        """Report completion or finish a pending window close."""
        started, self._auto_refresh_started = self._auto_refresh_started, 0
        if started and self.downloads.loaded:
            self._save_settings(
                replace(self._settings, last_auto_refresh=started)
            )
        if self._close_requested:
            self.close()
            return
        self._busy(busy=False)
        self.statusBar().showMessage(
            self.downloads.failures[0]
            if self.downloads.failures
            else "Refresh complete."
        )
        if self._import_result:
            self._report_import()
        elif self.downloads.adding and self.downloads.failures:
            QMessageBox.warning(self, "Add feed", self.downloads.failures[0])

    def _layout_changed(self) -> None:
        """Save header choices after the user's interaction settles."""
        self._settings_save_timer.start(250)

    def _save_layout(self) -> None:
        """Save header order and sorting preferences."""
        layout = self._articles_pane.article_list_settings()
        original = self._settings.article_list
        unread = self._settings.unread_first and (
            original.sort_column,
            original.sort_order,
        ) == (layout.sort_column, layout.sort_order)
        self._save_settings(
            replace(self._settings, article_list=layout, unread_first=unread)
        )
        self._articles_pane.setProperty("unreadFirst", unread)
        self._render()

    def _save_settings(self, settings: ReaderSettings) -> bool:
        """Report write errors and retain the previously saved preferences."""
        try:
            self._settings_repository.save(settings)
        except OSError as error:
            self.statusBar().showMessage(f"Could not save settings: {error}")
            return False
        self._settings = settings
        self.downloads.retention = settings.retention
        return True

    def _show_settings(self) -> None:
        """Apply preferences and ask before removing old articles."""
        if self._settings_save_timer.isActive():
            self._settings_save_timer.stop()
            self._save_layout()
        dialog = SettingsDialog(self._settings, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        settings = dialog.settings()
        if not self._save_settings(settings):
            return
        if dialog.apply_existing and confirm(
            self,
            "Delete excess unstarred articles?",
            f"Keep {settings.retention} unstarred articles per feed plus "
            "every star. Older unstarred articles will be permanently deleted.",
        ):
            self.library.apply_limit(settings.retention)
            self._entry = None
        self._articles_pane.apply_settings(settings.article_list)
        self._articles_pane.set_date_format(settings.date_format)
        self._preview_pane.set_date_format(settings.date_format)
        self._subscriptions_pane.set_show_empty(settings.show_empty_folders)
        apply_appearance(settings.appearance)
        self._render()

    def _focus_search(self) -> None:
        """Select the search field from its menu shortcut."""
        self.workspace.search.setFocus()

    def _privacy(self) -> None:
        """Open the Privacy Policy page, or say where to find it."""
        if not QDesktopServices.openUrl(QUrl(PRIVACY_URL)):
            QMessageBox.information(
                self,
                "Privacy Policy",
                f"The page couldn't be opened. Visit {PRIVACY_URL} in your "
                "browser.",
            )

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        """Wait for an active feed request before destroying Qt objects."""
        if self._settings_save_timer.isActive():
            self._settings_save_timer.stop()
            self._save_layout()
        if not self.downloads.interrupt():
            event.accept()
        else:
            self._close_requested = True
            self.setEnabled(False)
            self.statusBar().showMessage("Finishing refresh before closing…")
            event.ignore()
