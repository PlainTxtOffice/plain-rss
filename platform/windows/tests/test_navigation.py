"""Cover the sidebar's rows, selection and scroll position."""

from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from plain_rss.config.settings import SettingsRepository
from plain_rss.domains.feeds.opml import Outline
from plain_rss.domains.feeds.rss import (
    FeedFetcher,
    SubscriptionRepository,
    parse_feed,
)
from plain_rss.domains.library.reader import Library
from plain_rss.domains.library.store import open_library
from plain_rss.gui.views.root_window.panes.subscriptions import (
    COUNT,
    DEPTH,
    ICON,
    KEY,
    KIND,
    LABEL,
    STATE,
    SubscriptionListPane,
    folder_icon,
)
from plain_rss.gui.views.root_window.window import RootWindow

FOLDERS = ("News", "Technology", "Science", "Podcasts")


def _library(tmp_path: Path, *, folders: bool = True) -> Library:
    library = Library(open_library(tmp_path / "library.sqlite3"))
    outlines = [
        Outline(
            f"Feed {n:02}",
            f"https://feed{n}.example/rss",
            FOLDERS[n % 4] if folders and n < 12 else "",
        )
        for n in range(14)
    ]
    library.import_feeds(outlines)
    for n, outline in enumerate(outlines):
        items = "".join(
            f"<item><guid>{n}-{i}</guid><title>Article {n}-{i}</title></item>"
            for i in range(n + 1)
        )
        xml = f"<rss><channel><title>{outline.title}</title>{items}</channel></rss>"
        library.merge(outline.url, parse_feed(xml.encode(), outline.url), 200)
    return library


def _rows(pane: SubscriptionListPane) -> list[tuple[str, str, int]]:
    return [
        (
            pane.item(i).data(KIND),
            pane.item(i).data(LABEL),
            pane.item(i).data(DEPTH),
        )
        for i in range(pane.count())
    ]


def test_subscriptions_are_listed_under_their_folders(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = _library(tmp_path)
    pane = SubscriptionListPane()
    pane.render_scopes(library.feeds(), library.folders(), "all")
    rows = _rows(pane)

    assert rows[:5] == [
        ("section", "Library", 0),
        ("scope", "All articles", 0),
        ("scope", "Unread", 0),
        ("scope", "Starred", 0),
        ("section", "Folders", 0),
    ]
    start = rows.index(("folder", "News", 0))
    assert rows[start + 1 : start + 4] == [
        ("feed", "Feed 00", 1),
        ("feed", "Feed 04", 1),
        ("feed", "Feed 08", 1),
    ]
    assert rows[5:10] == [
        ("folder", "Unfiled", 0),
        ("feed", "Feed 12", 1),
        ("feed", "Feed 13", 1),
        ("folder", "Podcasts", 0),
        ("folder", "YouTube", 0),
    ]
    assert sum(1 for kind, *_ in rows if kind == "feed") == 14
    pane.close()
    app.processEvents()
    library.db.close()


def test_built_in_groups_have_their_own_icons(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = _library(tmp_path)
    pane = SubscriptionListPane()
    pane.render_scopes(library.feeds(), library.folders(), "all")
    icons = [
        (pane.item(i).data(KEY), pane.item(i).data(ICON))
        for i in range(pane.count())
        if pane.item(i).data(KIND) == "folder"
    ]

    # The user's folders keep the folder icon, even one named Podcasts.
    assert ("folder:Podcasts", "folder") in icons
    assert ("folder:News", "folder") in icons
    assert icons[:3] == [
        ("unfiled", "inbox"),
        ("podcasts", "podcast"),
        ("youtube", "video"),
    ]
    # Rows that are not folders draw no folder icon.
    assert all(
        not pane.item(i).data(ICON)
        for i in range(pane.count())
        if pane.item(i).data(KIND) != "folder"
    )
    pane.grab()  # Paints every row, including the outline icons.
    pane.close()
    app.processEvents()
    library.db.close()


def test_folder_icon_names_the_built_in_groups() -> None:
    assert folder_icon("unfiled") == "inbox"
    assert folder_icon("podcasts") == "podcast"
    assert folder_icon("youtube") == "video"
    assert folder_icon("folder:YouTube") == "folder"


def test_without_folders_subscriptions_are_listed_on_their_own(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = _library(tmp_path, folders=False)
    pane = SubscriptionListPane()
    pane.render_scopes(library.feeds(), library.folders(), "all")
    # The built-in groups are listed even when empty, unless that is off.
    assert [label for kind, label, _ in _rows(pane) if kind == "folder"] == [
        "Unfiled",
        "Podcasts",
        "YouTube",
    ]
    pane.set_show_empty(False)
    pane.render_scopes(library.feeds(), library.folders(), "all")
    rows = _rows(pane)

    assert ("section", "Subscriptions", 0) in rows
    assert not any(kind == "folder" for kind, *_ in rows)
    assert all(depth == 0 for *_, depth in rows)
    pane.close()
    app.processEvents()
    library.db.close()


def test_clicking_a_row_keeps_the_selection_and_scroll_position(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = _library(tmp_path)
    window = RootWindow(
        SubscriptionRepository(tmp_path / "legacy.json"),
        SettingsRepository(tmp_path / "settings.json"),
        FeedFetcher(),
        library,
    )
    monkeypatch.setattr(window, "refresh_feeds", lambda: None)
    window.resize(1000, 420)
    window.show()
    app.processEvents()
    pane = window._subscriptions_pane
    bar = pane.verticalScrollBar()
    assert bar.maximum() > 0
    choices = [
        i for i in range(pane.count()) if pane.item(i).data(KIND) != "section"
    ]

    # Bottom to top and back, so most clicks land on a scrolled list.
    for index in [*reversed(choices), *choices]:
        item = pane.item(index)
        key, label = item.data(KEY), item.data(LABEL)
        pane.scrollToItem(item)
        app.processEvents()
        position = bar.value()
        QTest.mouseClick(
            pane.viewport(),
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            pane.visualItemRect(item).center(),
        )
        app.processEvents()

        assert pane.item(index) is item
        assert pane.scope() == key
        assert [row.data(KEY) for row in pane.selectedItems()] == [key]
        assert window.workspace.title.text() == label
        assert bar.value() == position

    window.close()
    app.processEvents()
    library.db.close()


def _window(tmp_path: Path, library: Library) -> RootWindow:
    return RootWindow(
        SubscriptionRepository(tmp_path / "legacy.json"),
        SettingsRepository(tmp_path / "settings.json"),
        FeedFetcher(),
        library,
    )


def _index(pane: SubscriptionListPane, key: str) -> int:
    return next(i for i in range(pane.count()) if pane.item(i).data(KEY) == key)


def _press_arrow(pane: SubscriptionListPane, key: str) -> None:
    rect = pane.visualItemRect(pane.item(_index(pane, key)))
    QTest.mouseClick(
        pane.viewport(),
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(rect.left() + 16, rect.center().y()),
    )


def test_folder_arrow_collapses_without_changing_the_selection(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = _library(tmp_path)
    window = _window(tmp_path, library)
    monkeypatch.setattr(window, "refresh_feeds", lambda: None)
    window.resize(1000, 900)
    window.show()
    app.processEvents()
    pane = window._subscriptions_pane
    assert pane.scope() == "all"

    _press_arrow(pane, "folder:News")
    app.processEvents()
    rows = _rows(pane)
    news = rows.index(("folder", "News", 0))

    assert rows[news + 1][0] == "folder"
    assert pane.item(news).data(STATE) == "closed"
    assert pane.item(news).data(COUNT) == 1 + 5 + 9
    assert "collapsed" in pane.item(news).text()
    assert pane.scope() == "all"
    assert window.workspace.title.text() == "All articles"
    assert sum(1 for kind, *_ in rows if kind == "feed") == 11

    _press_arrow(pane, "folder:News")
    app.processEvents()
    assert pane.item(_index(pane, "folder:News")).data(STATE) == "open"
    assert sum(1 for kind, *_ in _rows(pane) if kind == "feed") == 14
    window.close()
    app.processEvents()
    library.db.close()


def test_collapsing_over_the_selected_feed_selects_its_folder(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = _library(tmp_path)
    window = _window(tmp_path, library)
    monkeypatch.setattr(window, "refresh_feeds", lambda: None)
    window.show()
    app.processEvents()
    pane = window._subscriptions_pane
    pane.setCurrentRow(_index(pane, "https://feed4.example/rss"))
    app.processEvents()
    assert window.workspace.title.text() == "Feed 04"

    # Left on a subscription moves to its folder; Left again folds it.
    QTest.keyClick(pane, Qt.Key.Key_Left)
    app.processEvents()
    assert pane.scope() == "folder:News"
    pane.setCurrentRow(_index(pane, "https://feed4.example/rss"))
    pane.set_folder_collapsed("folder:News", True)
    app.processEvents()

    assert pane.scope() == "folder:News"
    assert [row.data(KEY) for row in pane.selectedItems()] == ["folder:News"]
    assert window.workspace.title.text() == "News"
    assert len(window._visible) == 1 + 5 + 9

    QTest.keyClick(pane, Qt.Key.Key_Right)
    app.processEvents()
    assert pane.item(_index(pane, "folder:News")).data(STATE) == "open"
    assert pane.scope() == "folder:News"
    window.close()
    app.processEvents()
    library.db.close()


def test_collapsed_folders_are_remembered_and_reopen_for_a_shown_feed(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = _library(tmp_path)
    window = _window(tmp_path, library)
    window._subscriptions_pane.set_folder_collapsed("folder:News", True)
    window._subscriptions_pane.set_folder_collapsed("unfiled", True)
    window.close()
    app.processEvents()
    saved = SettingsRepository(tmp_path / "settings.json").load()
    assert saved.collapsed_folders == ("folder:News", "unfiled")

    window = _window(tmp_path, library)
    pane = window._subscriptions_pane
    assert pane.item(_index(pane, "folder:News")).data(STATE) == "closed"
    assert pane.item(_index(pane, "unfiled")).data(STATE) == "closed"

    # Showing a feed inside a collapsed folder, as after adding one, opens it.
    window._render("https://feed4.example/rss")
    assert pane.scope() == "https://feed4.example/rss"
    assert pane.item(_index(pane, "folder:News")).data(STATE) == "open"
    saved = SettingsRepository(tmp_path / "settings.json").load()
    assert saved.collapsed_folders == ("unfiled",)
    window.close()
    app.processEvents()
    library.db.close()


def test_collapsed_folders_setting_ignores_bad_values(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text(
        '{"schema_version": 1, "collapsed_folders": '
        '["folder:News", 7, "all", "unfiled", "folder:News"]}',
        encoding="utf-8",
    )
    loaded = SettingsRepository(path).load()
    assert loaded.collapsed_folders == ("folder:News", "unfiled")
    path.write_text('{"schema_version": 1}', encoding="utf-8")
    assert SettingsRepository(path).load().collapsed_folders == ()
