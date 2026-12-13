"""Regression coverage for migration, offline state, OPML and media feeds."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pytest

from plain_rss.domains.feeds.addresses import subscription_address
from plain_rss.domains.feeds.opml import read_opml, write_opml
from plain_rss.domains.feeds.rss import FeedFetcher, Subscription, SubscriptionRepository, parse_feed
from plain_rss.domains.library.reader import Library
from plain_rss.domains.library.store import open_library


URL = "https://news.example/feed"
XML = b"""<rss><channel><title>Publisher</title><item><guid>story</guid>
<title>Story</title><link>https://news.example/story</link>
<description><![CDATA[<p>One <b>searchable</b> paragraph.</p>]]></description>
</item></channel></rss>"""


def test_migration_merge_retention_and_restart(tmp_path: Path) -> None:
    legacy = SubscriptionRepository(tmp_path / "subscriptions.json")
    legacy.save([Subscription("My subscription", URL)])
    path = tmp_path / "reader.sqlite3"
    library = Library(open_library(path, legacy))
    first = parse_feed(XML, URL)
    second = replace(first.entries[0], guid="other", title="Second")
    library.merge(URL, replace(first, entries=(*first.entries, second)), 1)
    library.save_folder("Reading")
    library.move_feed(URL, "Reading")
    entry, = library.entries("folder:Reading", "story")
    library.mark([entry], read=True, star=True)
    library.merge(URL, first, 1)
    library.db.close()

    library = Library(open_library(path, legacy))
    star, = library.entries("starred", "SEARCHABLE")
    assert star.is_read and star.guid == "story"
    assert star.feed_title == "My subscription"
    assert len(library.entries("all", "")) == 2
    library.apply_limit(1)
    assert len(library.entries("all", "")) == 2
    library.remove_folder("Reading")
    assert len(library.entries("unfiled", "")) == 2
    library.remove_feed(URL)
    library.db.close()
    library = Library(open_library(path, legacy))
    assert not library.feeds()
    assert not library.entries("all", "")
    library.db.close()


def test_new_feed_retention_orders_by_date_and_preserves_stars() -> None:
    library = Library(open_library(":memory:"))
    parsed = parse_feed(XML, URL)
    library.merge(URL, parsed, 1, adding=True)
    library.mark(library.entries(URL, ""), star=True)
    entries = tuple(replace(parsed.entries[0], guid=str(i), published=f"2026-01-0{i}") for i in (1, 2, 3))
    library.merge(URL, replace(parsed, entries=entries), 2)
    assert {e.guid for e in library.entries(URL, "")} == {"story", "2", "3"}
    library.apply_limit(1)
    assert {e.guid for e in library.entries(URL, "")} == {"story", "3"}
    library.db.close()


def test_import_groups_and_counts() -> None:
    xml = b"""<opml><body><outline text="Outer"><outline text="Inner">
    <outline title="News &amp; More" xmlUrl="https://news.example/feed"/>
    <outline xmlUrl="https://news.example/feed"/><outline xmlUrl="bad"/>
    </outline></outline></body></opml>"""
    result = read_opml(xml, set())
    assert result.duplicates == result.invalid == 1
    assert result.feeds[0].folder == "Inner"
    assert read_opml(write_opml(result.feeds), set()).feeds == result.feeds
    library = Library(open_library(":memory:"))
    library.import_feeds(result.feeds)
    library.save_folder("Later", "Inner")
    assert library.feeds()[0].folder == "Later"
    with pytest.raises(ValueError):
        library.save_folder("later")
    library.db.close()


def test_opml_import_ignores_a_lone_feeds_container() -> None:
    wrapped = b"""<opml><body><outline text="feeds">
    <outline text="Show" xmlUrl="https://show.example/feed"/>
    <outline text="Tech"><outline xmlUrl="https://tech.example/feed"/></outline>
    </outline></body></opml>"""
    assert [f.folder for f in read_opml(wrapped, set()).feeds] == ["", "Tech"]
    beside = b"""<opml><body><outline text="Feeds">
    <outline xmlUrl="https://show.example/feed"/></outline>
    <outline xmlUrl="https://news.example/feed"/></body></opml>"""
    assert [f.folder for f in read_opml(beside, set()).feeds] == ["Feeds", ""]


def test_malformed_legacy_file_can_be_retried(tmp_path: Path) -> None:
    path = tmp_path / "subscriptions.json"
    path.write_text("{", encoding="utf-8")
    repository = SubscriptionRepository(path)
    library_path = tmp_path / "library.sqlite3"
    with pytest.raises(ValueError):
        open_library(library_path, repository)
    repository.save([Subscription("Recovered", URL)])
    library = Library(open_library(library_path, repository))
    assert library.feeds()[0].title == "Recovered"
    library.db.close()


def test_media_and_private_content() -> None:
    parsed = parse_feed(b"""<feed xmlns:media="http://search.yahoo.com/mrss/">
        <title>Channel</title><entry><id>yt:video:key</id><title>Episode</title>
        <link href="https://www.youtube.com/watch?v=key"/>
        <link rel="enclosure" type="audio/mpeg" href="https://media.example/a.mp3"/>
        <media:group><media:thumbnail url="https://media.example/t.jpg"/>
        <media:description>Episode &amp; notes
        https://site.example/video.</media:description></media:group>
        </entry></feed>""", URL)
    entry = parsed.entries[0]
    assert entry.images == ("https://media.example/t.jpg",)
    assert "Episode &amp; notes" in entry.summary
    assert '<a href="https://site.example/video">https://site.example/video</a>' in entry.summary
    assert "<br>" in entry.summary
    assert "Play audio" in entry.summary
    assert entry.guid == "yt:video:key"
    assert subscription_address("youtube.com/playlist?list=PL123").endswith("videos.xml?playlist_id=PL123")
    raw = b"""<rss><channel><item><description><![CDATA[<p style="background:url(x)">Read</p><script>ignore</script><img src="/image.png"><img src="file:///hidden">]]></description></item></channel></rss>"""
    entry = parse_feed(raw, URL).entries[0]
    assert entry.summary == "<p>Read</p>"
    assert entry.images == ("https://news.example/image.png",)


class Response(BytesIO):
    def __init__(self, address: str, payload: bytes) -> None:
        super().__init__(payload)
        self.headers = {"ETag": "version"}
        self.address = address

    def geturl(self) -> str:
        return self.address


def test_discovery_uses_final_page_address_and_validators() -> None:
    page = Response("https://news.example/blog/", b'<html><link rel="alternate" type="application/rss+xml" href="../feed"></html>')
    with patch("plain_rss.domains.feeds.rss.urlopen", side_effect=[page, Response(URL, XML)]) as transport:
        parsed = FeedFetcher.fetch_new("https://news.example")
    assert parsed.address == URL and parsed.etag == "version"
    assert transport.call_args.args[0].full_url == URL
