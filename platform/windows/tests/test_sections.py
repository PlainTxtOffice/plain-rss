"""Coverage for the sidebar's built-in Podcasts and YouTube groups."""

from pathlib import Path

import pytest

from plain_rss.config.settings import SettingsRepository
from plain_rss.domains.feeds.addresses import is_youtube_feed
from plain_rss.domains.feeds.opml import Outline, folder_name, read_opml
from plain_rss.domains.feeds.rss import parse_feed
from plain_rss.domains.library.reader import Library
from plain_rss.domains.library.sections import (
    export_name,
    no_folder_name,
    section,
)
from plain_rss.domains.library.store import SCHEMA_VERSION, open_library

SHOW = "https://show.example/feed"
NEWS = "https://news.example/feed"
CHANNEL = "https://www.youtube.com/feeds/videos.xml?channel_id=UC123"


def _rss(*enclosures: str) -> bytes:
    """Build a feed with one item per enclosure markup, "" for none."""
    items = "".join(
        f"<item><guid>{n}</guid><title>Item {n}</title>{markup}</item>"
        for n, markup in enumerate(enclosures)
    )
    return f"<rss><channel><title>Feed</title>{items}</channel></rss>".encode()


AUDIO = '<enclosure url="https://cdn.example/a.mp3" type="audio/mpeg"/>'
UNTYPED = '<enclosure url="https://cdn.example/a.M4A?x=1"/>'
IMAGE = '<enclosure url="https://cdn.example/a.jpg" type="image/jpeg"/>'


def _library(tmp_path: Path) -> Library:
    library = Library(open_library(tmp_path / "reader.sqlite3"))
    library.merge(SHOW, parse_feed(_rss(AUDIO, AUDIO), SHOW), 50, adding=True)
    library.merge(NEWS, parse_feed(_rss("", ""), NEWS), 50, adding=True)
    library.merge(CHANNEL, parse_feed(_rss(""), CHANNEL), 50, adding=True)
    return library


def _by_url(library: Library) -> dict:
    return {feed.url: feed for feed in library.feeds()}


def test_parser_calls_a_feed_a_podcast_when_half_its_entries_have_media() -> None:
    assert parse_feed(_rss(AUDIO, "")).is_podcast
    assert parse_feed(_rss(UNTYPED)).is_podcast
    assert not parse_feed(_rss(AUDIO, "", "")).is_podcast
    assert not parse_feed(_rss(IMAGE)).is_podcast
    assert not parse_feed(_rss()).is_podcast


def test_youtube_feed_addresses_are_recognized() -> None:
    assert is_youtube_feed(CHANNEL)
    assert not is_youtube_feed("https://www.youtube.com/watch?v=abc")
    assert not is_youtube_feed("https://example.com/feeds/videos.xml")


def test_feeds_without_a_folder_are_listed_in_their_group(
    tmp_path: Path,
) -> None:
    library = _library(tmp_path)
    feeds = _by_url(library)

    assert section(feeds[SHOW], []) == "podcasts"
    assert section(feeds[CHANNEL], []) == "youtube"
    assert section(feeds[NEWS], []) == "unfiled"
    assert len(library.entries("podcasts", "")) == 2
    assert len(library.entries("youtube", "")) == 1
    assert len(library.entries("unfiled", "")) == 2

    # A feed in the user's own folder stays there.
    library.save_folder("Listening")
    library.move_feed(SHOW, "Listening")
    feeds = _by_url(library)
    assert section(feeds[SHOW], library.folders()) == "folder:Listening"
    assert library.entries("podcasts", "") == ()
    assert len(library.entries("folder:Listening", "")) == 2
    library.db.close()


def test_a_folder_named_like_a_group_stands_in_for_it(tmp_path: Path) -> None:
    library = _library(tmp_path)
    # Such a folder can only come from an earlier version.
    library.db.execute("INSERT INTO folder VALUES('podcasts')")
    library.db.commit()
    folders = library.folders()
    show = _by_url(library)[SHOW]

    assert section(show, folders) == "folder:podcasts"
    assert export_name(show, folders) == "podcasts"
    assert no_folder_name(show, folders) == ""
    assert len(library.entries("folder:podcasts", "")) == 2
    # It keeps its name when saved again, and no new folder can take it.
    assert library.save_folder("Podcasts", "podcasts") == "Podcasts"
    with pytest.raises(ValueError, match="Podcasts or YouTube"):
        library.save_folder("YouTube")
    library.db.close()


def test_export_names_and_import_round_trip(tmp_path: Path) -> None:
    library = _library(tmp_path)
    feeds = _by_url(library)

    assert export_name(feeds[SHOW], []) == "Podcasts"
    assert export_name(feeds[CHANNEL], []) == "YouTube"
    assert export_name(feeds[NEWS], []) == ""
    assert no_folder_name(feeds[SHOW], []) == "Podcasts"
    assert no_folder_name(feeds[NEWS], []) == "Unfiled"

    # Importing a folder with a group's name leaves its feeds in no folder,
    # so they land in the group again.
    opml = (
        b'<opml><body><outline text="Podcasts">'
        b'<outline text="Show" xmlUrl="https://other.example/feed"/>'
        b"</outline></body></opml>"
    )
    assert read_opml(opml, set()).feeds == [
        Outline("Show", "https://other.example/feed", "")
    ]
    with pytest.raises(ValueError, match="other than Unfiled"):
        folder_name("youtube")
    library.db.close()


def test_an_unchecked_feed_refreshes_without_cache_validators(
    tmp_path: Path,
) -> None:
    path = tmp_path / "reader.sqlite3"
    library = _library(tmp_path)
    library.db.execute("UPDATE feed SET etag='tag', modified='then'")
    library.db.execute("UPDATE feed SET podcast=NULL WHERE url=?", (NEWS,))
    library.db.commit()
    feeds = _by_url(library)

    assert (feeds[NEWS].etag, feeds[NEWS].modified) == ("", "")
    assert feeds[NEWS].podcast is None
    assert (feeds[SHOW].etag, feeds[SHOW].modified) == ("tag", "then")

    # A download without entries keeps the earlier answer.
    library.merge(SHOW, parse_feed(_rss(), SHOW), 50)
    assert _by_url(library)[SHOW].podcast
    library.db.close()

    # A version 2 library gains the column and stays unchecked.
    db = open_library(path)
    db.execute("ALTER TABLE feed DROP COLUMN podcast")
    db.execute("PRAGMA user_version = 2")
    db.commit()
    db.close()
    library = Library(open_library(path))
    version = library.db.execute("PRAGMA user_version").fetchone()[0]
    assert version == SCHEMA_VERSION
    assert all(feed.podcast is None for feed in library.feeds())
    library.db.close()


def test_show_empty_folders_setting_defaults_on_and_is_saved(
    tmp_path: Path,
) -> None:
    path = tmp_path / "settings.json"
    path.write_text(
        '{"schema_version": 1, "collapsed_folders": ["podcasts", "youtube"]}',
        encoding="utf-8",
    )
    loaded = SettingsRepository(path).load()
    assert loaded.show_empty_folders
    assert loaded.collapsed_folders == ("podcasts", "youtube")

    path.write_text(
        '{"schema_version": 1, "show_empty_folders": false}', encoding="utf-8"
    )
    assert not SettingsRepository(path).load().show_empty_folders
