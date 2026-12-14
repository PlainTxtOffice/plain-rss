"""Cover the fixes brought over from the mobile apps for Windows 1.0.0."""

import sqlite3
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request

import pytest
from PySide6.QtWidgets import QApplication

from plain_rss.config.settings import ReaderSettings, SettingsRepository
from plain_rss.domains.feeds.addresses import (
    is_secure,
    secure_address,
    subscription_address,
)
from plain_rss.domains.feeds.opml import read_opml
from plain_rss.domains.feeds.rss import (
    FeedFetcher,
    SubscriptionRepository,
    _SecureRedirects,
    parse_feed,
)
from plain_rss.domains.library.reader import Library
from plain_rss.domains.library.store import SCHEMA_VERSION, open_library
from plain_rss.gui.views.root_window.window import RootWindow
from plain_rss.gui.views.settings.settings_dialog import SettingsDialog

URL = "https://news.example/feed"


def _undated(*guids: str, title: str = "Publisher") -> bytes:
    items = "".join(
        f"<item><guid>{guid}</guid><title>{guid}</title></item>"
        for guid in guids
    )
    return f"<rss><channel><title>{title}</title>{items}</channel></rss>".encode()


def _guids(library: Library) -> set[str]:
    return {entry.guid for entry in library.entries(URL, "")}


# Addresses


def test_subscriptions_are_stored_as_https() -> None:
    assert subscription_address(" example.com/feed.xml ") == "https://example.com/feed.xml"
    assert subscription_address("http://Example.COM/Feed") == "https://example.com/Feed"
    assert subscription_address("http://example.com:80/a") == "https://example.com/a"
    assert subscription_address("https://example.com:8443/a?b=C") == "https://example.com:8443/a?b=C"
    assert subscription_address("ftp://example.com/feed") == ""


def test_plain_http_is_never_loadable() -> None:
    assert is_secure("https://example.com/a")
    assert not is_secure("http://example.com/a")
    assert not is_secure("http://192.168.1.20/a")
    assert secure_address("http://example.com/a?b=1#c") == "https://example.com/a?b=1#c"
    assert secure_address("https://example.com/a") == "https://example.com/a"


def test_reader_loads_http_images_over_https() -> None:
    xml = b"""<rss><channel><title>Feed</title><item><title>Item</title>
    <description><![CDATA[<img src="http://example.com/a.png">Text]]></description>
    </item></channel></rss>"""
    (entry,) = parse_feed(xml, URL).entries
    assert entry.images == ("https://example.com/a.png",)


def test_import_stores_http_entries_as_https() -> None:
    xml = b"""<opml><body>
    <outline text="Old" xmlUrl="http://old.example/feed"/>
    <outline text="Same" xmlUrl="https://old.example/feed"/>
    </body></opml>"""
    result = read_opml(xml, set())
    assert [feed.url for feed in result.feeds] == ["https://old.example/feed"]
    assert result.duplicates == 1


def test_saved_http_feed_is_fetched_over_https() -> None:
    xml = _undated("a")

    class Response(BytesIO):
        headers: dict[str, str] = {}

        def geturl(self) -> str:
            return URL

    with patch("plain_rss.domains.feeds.rss.urlopen", return_value=Response(xml)) as transport:
        FeedFetcher.fetch("http://news.example/feed")
    assert transport.call_args.args[0].full_url == URL


def test_redirect_to_http_is_refused() -> None:
    handler = _SecureRedirects()
    request = Request(URL)
    with pytest.raises(HTTPError, match="insecure"):
        handler.redirect_request(request, BytesIO(), 302, "Found", {}, "http://news.example/feed")  # type: ignore[arg-type]
    followed = handler.redirect_request(request, BytesIO(), 302, "Found", {}, "https://www.news.example/feed")  # type: ignore[arg-type]
    assert followed is not None and followed.full_url == "https://www.news.example/feed"


# Parser


def test_blank_lines_before_the_declaration_are_accepted() -> None:
    xml = b'\n\n  <?xml version="1.0" encoding="UTF-8"?>\n' + _undated("a", title="Feed")
    parsed = parse_feed(xml, URL)
    assert parsed.title == "Feed"
    assert len(parsed.entries) == 1


# Retention


def test_new_undated_article_survives_retention() -> None:
    library = Library(open_library(":memory:"))
    stored = ("b0", "b1", "b2", "b3", "b4")
    library.merge(URL, parse_feed(_undated(*stored), URL), 5, adding=True)
    assert _guids(library) == set(stored)
    # The publisher adds an article at the top whose GUID sorts after every
    # stored one.
    listing = parse_feed(_undated("z9", *stored), URL)
    for _ in range(3):
        library.merge(URL, listing, 5)
        assert _guids(library) == {"z9", "b0", "b1", "b2", "b3"}
    library.db.close()


def test_undated_feed_longer_than_the_limit_keeps_the_same_articles() -> None:
    library = Library(open_library(":memory:"))
    listing = parse_feed(_undated(*(str(i) for i in range(10))), URL)
    library.merge(URL, listing, 3, adding=True)
    for _ in range(3):
        library.merge(URL, listing, 3)
        assert _guids(library) == {"0", "1", "2"}
    library.db.close()


def test_library_from_before_the_first_seen_stamp_is_upgraded(tmp_path: Path) -> None:
    path = tmp_path / "reader.sqlite3"
    library = Library(open_library(path))
    library.merge(URL, parse_feed(_undated("a", "b"), URL), 5, adding=True)
    library.db.execute("ALTER TABLE article DROP COLUMN seen")
    library.db.execute("ALTER TABLE feed DROP COLUMN podcast")
    library.db.execute("PRAGMA user_version = 1")
    library.db.commit()
    library.db.close()

    library = Library(open_library(path))
    assert library.db.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert _guids(library) == {"a", "b"}
    library.merge(URL, parse_feed(_undated("c", "a", "b"), URL), 2)
    assert _guids(library) == {"c", "a"}
    library.db.close()


def test_library_from_a_newer_version_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "reader.sqlite3"
    db = sqlite3.connect(path)
    db.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    db.close()
    with pytest.raises(ValueError, match="newer version"):
        open_library(path)


# Imported names


def test_imported_name_survives_the_first_refresh() -> None:
    xml = b"""<opml><body>
    <outline text="My Name For It" xmlUrl="https://a.example/feed"/>
    <outline text="Publisher" xmlUrl="https://b.example/feed"/>
    <outline xmlUrl="https://c.example/feed"/>
    </body></opml>"""
    library = Library(open_library(":memory:"))
    library.import_feeds(read_opml(xml, set()).feeds)
    for host in "abc":
        address = f"https://{host}.example/feed"
        library.merge(address, parse_feed(_undated("x"), address), 200)
    titles = {feed.url: feed.title for feed in library.feeds()}
    assert titles["https://a.example/feed"] == "My Name For It"
    assert titles["https://b.example/feed"] == "Publisher"
    assert titles["https://c.example/feed"] == "Publisher"
    # The same name as the publisher's is not a choice, so later publisher
    # renames still apply; a name the user kept does not change.
    for host in "abc":
        address = f"https://{host}.example/feed"
        renamed = parse_feed(_undated("x", title="Publisher Renamed"), address)
        library.merge(address, renamed, 200)
    titles = {feed.url: feed.title for feed in library.feeds()}
    assert titles["https://a.example/feed"] == "My Name For It"
    assert titles["https://b.example/feed"] == "Publisher Renamed"
    assert titles["https://c.example/feed"] == "Publisher Renamed"
    library.db.close()


# Window


def _window(tmp_path: Path, library: Library) -> RootWindow:
    return RootWindow(
        SubscriptionRepository(tmp_path / "legacy.json"),
        SettingsRepository(tmp_path / "settings.json"),
        FeedFetcher(),
        library,
    )


def test_automatic_refresh_is_recorded_only_when_a_feed_loads(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = Library(open_library(tmp_path / "library.sqlite3"))
    library.merge(URL, parse_feed(_undated("a"), URL), 200, adding=True)
    window = _window(tmp_path, library)
    clock = [1_000_000]
    monkeypatch.setattr("plain_rss.gui.views.root_window.window.time", lambda: clock[0])
    starts: list[int] = []
    monkeypatch.setattr(window, "refresh_feeds", lambda: starts.append(clock[0]))

    # Opening offline: one attempt, and the time is not recorded.
    window.refresh_if_stale()
    window.downloads.loaded = 0
    window._finished()
    assert starts == [1_000_000]
    assert window._settings.last_auto_refresh == 0

    # A window activated again at once does not hammer the network.
    clock[0] += 10
    window.refresh_if_stale()
    assert len(starts) == 1

    # A minute later it tries again, and a feed that loads records the time.
    clock[0] += 60
    window.refresh_if_stale()
    window.downloads.loaded = 1
    window._finished()
    assert len(starts) == 2
    assert window._settings.last_auto_refresh == clock[0]

    # Within fifteen minutes of a refresh that loaded, it does not refresh.
    clock[0] += 120
    window.refresh_if_stale()
    assert len(starts) == 2
    window.close()
    app.processEvents()
    library.db.close()


def test_settings_show_the_version(monkeypatch) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    with patch("plain_rss.gui.views.settings.settings_dialog.app_version", return_value="1.0.0") as version:
        dialog = SettingsDialog(ReaderSettings(), None)  # type: ignore[arg-type]
    version.assert_called_once_with("plain-rss")
    assert dialog.version.text() == "PlainRSS 1.0.0"
    dialog.close()
    app.processEvents()
    assert replace(ReaderSettings(), retention=50).retention == 50
