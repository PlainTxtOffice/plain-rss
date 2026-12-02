"""Prepare publisher content for offline reading and explicit image loading."""

from __future__ import annotations

import re
from html import escape
from html.parser import HTMLParser

from plain_rss.domains.feeds.addresses import secure_address, web_address

_FORMATTING = frozenset(
    [
        "p",
        "br",
        "div",
        "b",
        "strong",
        "i",
        "em",
        "ul",
        "ol",
        "li",
        "blockquote",
        "pre",
        "code",
        "h1",
        "h2",
        "h3",
        "h4",
        "hr",
    ]
)
_HIDDEN = frozenset({"script", "style", "iframe", "object", "svg"})
MAX_IMAGES = 40


class ReaderContent(HTMLParser):
    """Keep readable markup and collect bounded remote image references."""

    def __init__(self, base: str) -> None:
        """Initialize the sanitized article fragment."""
        super().__init__()
        self.base = base
        self.fragments: list[str] = []
        self.images: list[str] = []
        self.hidden: list[str] = []
        self.words: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        """Keep formatting, web links and remote image references."""
        if tag in _HIDDEN:
            self.hidden.append(tag)
        if self.hidden:
            return
        fields = dict(attrs)
        if tag in _FORMATTING:
            self.fragments.append(f"<{tag}>")
        elif tag == "a":
            address = web_address(fields.get("href") or "", self.base)
            if address:
                self.fragments.append(f'<a href="{escape(address)}">')
        elif tag == "img" and len(self.images) < MAX_IMAGES:
            # Images load over HTTPS only: an http address is asked for
            # as HTTPS.
            address = secure_address(
                web_address(fields.get("src") or "", self.base)
            )
            if address and address not in self.images:
                self.images.append(address)

    def handle_endtag(self, tag: str) -> None:
        """Close only accepted elements."""
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
        elif tag in _FORMATTING or tag == "a":
            self.fragments.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        """Escape visible text and retain its searchable representation."""
        if not self.hidden:
            self.fragments.append(escape(data, quote=False))
            self.words.append(data)


def media_description(description: str) -> str:
    """Preserve video description line breaks and link plain web addresses."""
    parts: list[str] = []
    previous = 0
    for match in re.finditer(r"https?://[^\s<>\"']+", description):
        address = match.group().rstrip(".,;:!?)")
        parts.append(escape(description[previous : match.start()]))
        safe = escape(address)
        parts.append(
            f'<a href="{safe}">{safe}</a>' if web_address(address) else safe
        )
        previous = match.start() + len(address)
    parts.append(escape(description[previous:]))
    return "".join(parts).replace("\n", "<br>")
