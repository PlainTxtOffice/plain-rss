"""Desktop reader menus, shared actions and system keyboard shortcuts."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QMessageBox

from plain_rss.gui.feedback import add_feedback_action

if TYPE_CHECKING:
    from PySide6.QtWidgets import QMainWindow, QMenu


def _action(
    menu: QMenu, label: str, shortcut: QKeySequence.StandardKey | None = None
) -> QAction:
    """Give buttons and menus a single action with an optional shortcut."""
    action = menu.addAction(label)
    if shortcut is not None:
        action.setShortcut(shortcut)
    return action


class ReaderMenus:
    """Expose menu commands for binding to the open reader window."""

    def __init__(self, window: QMainWindow) -> None:
        """Build native menus in desktop reading order."""
        key = QKeySequence.StandardKey
        file = window.menuBar().addMenu("&File")
        self.import_opml = _action(file, "Import OPML…")
        self.export_opml = _action(file, "Export OPML…")
        self.export_json = _action(file, "Export JSON...")
        file.addSeparator()
        self.settings = _action(file, "Settings...")
        _action(file, "Quit", key.Quit).triggered.connect(window.close)

        feeds = window.menuBar().addMenu("&Feeds")
        self.add = _action(feeds, "Add feed", key.New)
        self.refresh = _action(feeds, "Refresh", key.Refresh)
        feeds.addSeparator()
        self.rename = _action(feeds, "Rename feed…")
        self.move = _action(feeds, "Move to folder…")
        self.remove = _action(feeds, "Remove feed…", key.Delete)

        folders = window.menuBar().addMenu("F&olders")
        self.new_folder = _action(folders, "New folder…")
        self.rename_folder = _action(folders, "Rename folder…")
        self.remove_folder = _action(folders, "Remove folder…")

        articles = window.menuBar().addMenu("&Article")
        self.open = _action(articles, "Open article", key.Open)
        self.toggle_read = _action(articles, "Mark read")
        self.star = _action(articles, "Star")
        self.images = _action(articles, "Load images")
        self.mark_all = _action(articles, "Mark visible as read…")
        self.search = _action(articles, "Search articles", key.Find)

        help_menu = window.menuBar().addMenu("&Help")
        add_feedback_action(help_menu, window, "Plain RSS", "plain-rss")
        self.privacy = _action(help_menu, "Privacy")
        _action(help_menu, "About Plain RSS").triggered.connect(
            lambda: QMessageBox.about(
                window,
                "About Plain RSS",
                "Plain RSS\nA desktop RSS and Atom reader.",
            )
        )
