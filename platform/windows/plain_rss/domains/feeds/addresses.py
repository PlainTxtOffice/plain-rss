"""Validate reader links and discover subscription addresses."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, urljoin, urlsplit, urlunsplit

_YOUTUBE = {
    "youtube.com",
    "www.youtube.com",
    "music.youtube.com",
    "m.youtube.com",
}
_FEED_TYPES = {
    "application/atom+xml",
    "application/rss+xml",
    "application/rdf+xml",
}


def web_address(value: str, base: str = "") -> str:
    """Resolve a web link while excluding credentials and non-web schemes."""
    try:
        address = urljoin(base, value.strip()) if value.strip() else ""
        parts = urlsplit(address)
        if (
            parts.scheme in {"http", "https"}
            and parts.hostname
            and parts.username is None
            and parts.port != 0
            and not any(
                c.isspace() or not c.isprintable() or c == "\\" for c in address
            )
        ):
            return address
    except ValueError:
        return ""
    return ""


def is_secure(address: str) -> bool:
    """Return whether the reader may load ``address``, which means HTTPS."""
    return urlsplit(address).scheme == "https"


def secure_address(address: str) -> str:
    """Return the HTTPS form of a web address, the only form the reader loads.

    - An ``http://`` address keeps its host, path and query; port 80 is dropped.
    - Any other address is returned unchanged.
    """
    parts = urlsplit(address)
    if parts.scheme != "http":
        return address
    return urlunsplit(
        (
            "https",
            parts.netloc.removesuffix(":80"),
            parts.path,
            parts.query,
            parts.fragment,
        )
    )


def subscription_address(value: str) -> str:
    """Store a subscription as HTTPS and resolve YouTube feed IDs.

    - A bare address gets ``https://`` and an ``http://`` address becomes HTTPS.
    - The host is lowercased, because its case never matters and two spellings
      must not become two subscriptions.
    """
    address = value.strip()
    if "://" not in address:
        address = f"https://{address}"
    address = secure_address(web_address(address))
    parts = urlsplit(address)
    if parts.netloc != parts.netloc.lower():
        address = urlunsplit(parts._replace(netloc=parts.netloc.lower()))
        parts = urlsplit(address)
    if parts.hostname in _YOUTUBE:
        path = parts.path.strip("/").split("/")
        if (
            path[1:]
            and path[0] == "channel"
            and re.fullmatch(r"UC[\w-]{22}", path[1], re.ASCII)
        ):
            return (
                f"https://www.youtube.com/feeds/videos.xml?channel_id={path[1]}"
            )
        playlist = parse_qs(parts.query).get("list", [""])[0]
        if path[0] == "playlist" and re.fullmatch(
            r"[\w-]{1,64}", playlist, re.ASCII
        ):
            return f"https://www.youtube.com/feeds/videos.xml?playlist_id={playlist}"
    return address


def is_youtube_feed(address: str) -> bool:
    """Identify the feed YouTube publishes for a channel or playlist."""
    parts = urlsplit(web_address(address))
    return parts.hostname in _YOUTUBE and parts.path == "/feeds/videos.xml"


def is_video(address: str) -> bool:
    """Identify public YouTube watch links."""
    parts = urlsplit(web_address(address))
    if parts.hostname == "youtu.be":
        return bool(parts.path.strip("/"))
    return parts.hostname in _YOUTUBE and (
        parts.path == "/watch" or parts.path.startswith(("/shorts/", "/live/"))
    )


class FeedDiscovery(HTMLParser):
    """Find the first usable feed advertised by a website."""

    def __init__(self, page_url: str) -> None:
        """Resolve relative alternate links against the downloaded page."""
        super().__init__()
        self.page_url = page_url
        self.feed_url = ""

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        """Read alternate RSS and Atom link elements."""
        fields = dict(attrs)
        if (
            not self.feed_url
            and tag == "link"
            and "alternate" in (fields.get("rel") or "").lower().split()
            and (fields.get("type") or "").lower() in _FEED_TYPES
        ):
            self.feed_url = web_address(fields.get("href") or "", self.page_url)
