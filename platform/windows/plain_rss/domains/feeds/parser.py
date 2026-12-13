"""Normalize RSS and Atom entries for the private desktop reader."""

from __future__ import annotations

from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from html import escape
from typing import Any
from urllib.parse import urlsplit

import defusedxml.ElementTree

from plain_rss.domains.feeds.addresses import web_address
from plain_rss.domains.feeds.content import ReaderContent, media_description
from plain_rss.domains.feeds.models import FeedEntry, ParsedFeed

ISO_DATE_LENGTH = 10
_MEDIA_EXTENSIONS = frozenset(
    {
        "mp3",
        "m4a",
        "m4b",
        "aac",
        "ogg",
        "oga",
        "opus",
        "wav",
        "flac",
        "mp4",
        "m4v",
        "mov",
    }
)
type XmlElement = Any


def parse_feed(payload: bytes, base: str = "") -> ParsedFeed:
    """Normalize an RSS 2.0 or Atom XML document into a parsed feed."""
    # Blank lines before the XML declaration are a common publishing slip
    # that the XML parser rejects.
    root = defusedxml.ElementTree.fromstring(payload.lstrip())
    if _local_name(root.tag) not in {"rss", "feed", "RDF"}:
        msg = "Expected RSS or Atom."
        raise defusedxml.ElementTree.ParseError(msg)
    is_rss = _local_name(root.tag) == "rss"
    feed_element = _first_child(root, "channel") if is_rss else root
    if feed_element is None:
        msg = "RSS document has no channel element"
        raise defusedxml.ElementTree.ParseError(msg)

    feed_title = _child_text(feed_element, "title") or "Untitled feed"
    is_rdf = _local_name(root.tag) == "RDF"
    if is_rdf:
        channel = _first_child(root, "channel")
        if channel is not None:
            feed_title = _child_text(channel, "title") or feed_title
    entry_name = "item" if is_rss or is_rdf else "entry"
    elements = [
        element
        for element in feed_element
        if _local_name(element.tag) == entry_name
    ]
    entries = tuple(
        _parse_entry(element, feed_title, base) for element in elements
    )
    episodes = sum(1 for element in elements if _is_episode(element))
    return ParsedFeed(
        title=feed_title,
        entries=entries,
        is_podcast=episodes > 0 and episodes * 2 >= len(elements),
    )


def _is_episode(element: XmlElement) -> bool:
    """Tell whether an entry carries an audio or video attachment.

    - The attachment's type decides. Without a usable type, a known media
      file extension does.
    """
    for child in element:
        if (
            _local_name(child.tag) != "enclosure"
            and child.get("rel") != "enclosure"
        ):
            continue
        kind = child.get("type", "").strip().lower()
        if kind.startswith(("audio/", "video/")):
            return True
        if kind in {"", "application/octet-stream"}:
            address = child.get("url") or child.get("href") or ""
            path = urlsplit(address).path.lower()
            if path.rpartition(".")[2] in _MEDIA_EXTENSIONS:
                return True
    return False


def _parse_entry(element: XmlElement, feed_title: str, base: str) -> FeedEntry:
    """Create a normalized entry from an RSS item or Atom entry."""
    link = web_address(_entry_link(element), base)
    group = _first_child(element, "group")
    content = _article_content(element, link or base)
    if group is not None and not content.fragments:
        content.feed(media_description(_child_text(group, "description")))
        content.close()
    if group is not None:
        thumbnail = _first_child(group, "thumbnail")
        if thumbnail is not None:
            content.handle_starttag("img", [("src", thumbnail.get("url"))])
    attachments = _attachment_links(element, link or base)
    title = _child_text(element, "title") or "Untitled article"
    published = _normalize_published(
        _child_text(element, "pubDate", "published", "updated", "date")
    )
    return FeedEntry(
        feed_title=feed_title,
        title=title,
        link=link,
        summary=attachments + "".join(content.fragments),
        guid=_child_text(element, "guid", "id")
        or link
        or f"{title}|{published or ''}",
        images=tuple(content.images),
        search_text=" ".join(content.words),
        published=published,
    )


def _article_content(element: XmlElement, base: str) -> ReaderContent:
    """Preserve mixed XHTML and escaped HTML through the same allowlist."""
    content = ReaderContent(base)
    for name in ("encoded", "content", "summary", "description"):
        child = _first_child(element, name)
        if child is None:
            continue
        if len(child):
            pending = [(child, False)]
            while pending:
                node, closing = pending.pop()
                tag = _local_name(node.tag)
                if closing:
                    content.handle_endtag(tag)
                    if node is not child:
                        content.handle_data(node.tail or "")
                else:
                    content.handle_starttag(tag, list(node.attrib.items()))
                    content.handle_data(node.text or "")
                    pending.append((node, True))
                    pending.extend((sub, False) for sub in reversed(node))
            break
        if child.text and child.text.strip():
            content.feed(child.text.strip())
            break
    content.close()
    return content


def _entry_link(element: XmlElement) -> str:
    """Return the preferred link from an RSS item or Atom entry."""
    for child in element:
        if _local_name(child.tag) != "link":
            continue
        if child.get("rel") in {None, "alternate"} and child.get("href"):
            return child.get("href", "")
        if child.text and child.text.strip():
            return child.text.strip()
    return ""


def _child_text(element: XmlElement, *names: str) -> str:
    """Return the first nonempty direct child text matching ``names``."""
    for name in names:
        for child in element:
            if _local_name(child.tag) != name:
                continue
            value = "".join(child.itertext()).strip()
            if value:
                return value
    return ""


def _first_child(
    element: XmlElement,
    name: str,
) -> XmlElement | None:
    """Return a direct child by local XML tag name."""
    return next(
        (child for child in element if _local_name(child.tag) == name),
        None,
    )


def _local_name(tag: str) -> str:
    """Strip an XML namespace from a tag name."""
    return tag.rsplit("}", maxsplit=1)[-1]


def _attachment_links(element: XmlElement, base: str) -> str:
    """Create external links for RSS and Atom enclosures."""
    links = []
    for child in element:
        if (
            _local_name(child.tag) != "enclosure"
            and child.get("rel") != "enclosure"
        ):
            continue
        address = web_address(child.get("url") or child.get("href") or "", base)
        if address:
            kind = child.get("type", "").lower().partition("/")[0]
            label = {
                "video": "Play video",
                "audio": "Play audio",
                "image": "Open image",
            }.get(kind, "Open attachment")
            links.append(f'<p><a href="{escape(address)}">{label}</a></p>')
    return "".join(links)


def _normalize_published(value: str) -> str | None:
    """Return an RSS or Atom publication value as ISO 8601 when possible."""
    if not value:
        return None
    if len(value) == ISO_DATE_LENGTH:
        try:
            return datetime.fromisoformat(value).date().isoformat()
        except ValueError:
            return None

    try:
        timestamp = datetime.fromisoformat(
            f"{value[:-1]}+00:00" if value.endswith("Z") else value,
        )
    except ValueError:
        try:
            timestamp = parsedate_to_datetime(value)
        except (TypeError, ValueError, IndexError):
            return None

    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    else:
        timestamp = timestamp.astimezone(UTC)
    return timestamp.isoformat()
