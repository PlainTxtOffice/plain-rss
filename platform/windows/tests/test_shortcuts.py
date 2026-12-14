"""Check Help > Keyboard Shortcuts lists the keys the menus really use."""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication

from plain_rss.config.settings import SettingsRepository
from plain_rss.domains.feeds.rss import FeedFetcher, SubscriptionRepository
from plain_rss.domains.library.reader import Library
from plain_rss.domains.library.store import open_library
from plain_rss.gui import shortcuts
from plain_rss.gui.views.root_window.window import RootWindow


@pytest.fixture
def window(tmp_path: Path):  # noqa: ANN201
    QApplication.instance() or QApplication([])
    library = Library(open_library(tmp_path / "library.sqlite3"))
    window = RootWindow(
        SubscriptionRepository(tmp_path / "legacy.json"),
        SettingsRepository(tmp_path / "settings.json"),
        FeedFetcher(),
        library,
    )
    yield window
    window.close()
    library.db.close()


def test_rows_come_from_the_menus(window: RootWindow) -> None:
    rows = shortcuts.shortcut_rows(window)
    assert ("Feeds", "Refresh", "F5") in rows
    assert ("Feeds", "Add feed", "Ctrl+N") in rows
    assert ("Article", "Search articles", "Ctrl+F") in rows
    assert ("Help", "Keyboard Shortcuts", "Ctrl+/") in rows
    # Commands without a key are left out; pane keys come last.
    assert not any(command == "Rename feed" for _, command, _ in rows)
    assert rows[-len(shortcuts.PANE_KEYS) :] == list(shortcuts.PANE_KEYS)


def test_a_changed_key_shows_up(window: RootWindow) -> None:
    window.menus.star.setShortcut("Ctrl+D")
    assert ("Article", "Star", "Ctrl+D") in shortcuts.shortcut_rows(window)


def test_help_menu_opens_the_list(
    window: RootWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    shown: list[list[tuple[str, str, str]]] = []
    monkeypatch.setattr(
        shortcuts.ShortcutsDialog, "exec", lambda dialog: shown.append(
            [
                tuple(dialog.table.item(row, col).text() for col in range(3))
                for row in range(dialog.table.rowCount())
            ]
        )
    )
    action = next(
        a for a in window.findChildren(QAction) if a.text() == "Keyboard Shortcuts"
    )
    action.trigger()
    assert shown == [shortcuts.shortcut_rows(window)]


def test_every_listed_key_is_a_real_key(window: RootWindow) -> None:
    # Qt's standard Quit key showed as "Exit", a key no keyboard has.
    keys = [keys for _, _, keys in shortcuts.shortcut_rows(window)]
    assert "Exit" not in keys
    assert ("File", "Quit", "Ctrl+Q") in shortcuts.shortcut_rows(window)
    assert ("Window", "Close PlainRSS", "Alt+F4") in shortcuts.shortcut_rows(window)


def test_menus_leave_a_gap_before_shortcuts(window: RootWindow) -> None:
    from PySide6.QtWidgets import QMenu

    from plain_rss.gui.views.root_window.menus import SHORTCUT_GAP

    help_menu = next(
        menu for menu in window.findChildren(QMenu) if menu.title() == "&Help"
    )
    natural = QMenu()
    for action in help_menu.actions():
        natural.addAction(action)
    assert help_menu.minimumWidth() >= natural.sizeHint().width() + SHORTCUT_GAP
