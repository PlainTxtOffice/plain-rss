"""Windows RSS subscriptions, downloaded feeds and article identities."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Subscription:
    """A feed URL saved by the reader."""

    title: str
    url: str


@dataclass(frozen=True, slots=True)
class FeedEntry:
    """A normalized RSS or Atom article with an ISO publication date."""

    feed_title: str
    title: str
    link: str
    summary: str
    published: str | None
    guid: str = ""
    feed_url: str = ""
    images: tuple[str, ...] = ()
    search_text: str = ""
    is_read: bool = False
    starred: bool = False


@dataclass(frozen=True, slots=True)
class ParsedFeed:
    """A feed and its normalized entries."""

    title: str
    entries: tuple[FeedEntry, ...]
    address: str = ""
    etag: str = ""
    modified: str = ""
    unchanged: bool = False
    # At least half of the entries carry an audio or video attachment.
    is_podcast: bool = False
