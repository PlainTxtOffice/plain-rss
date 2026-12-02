"""Feed retrieval, parsing, and subscription persistence services."""

from __future__ import annotations

from dataclasses import replace
from http import HTTPStatus
from http.client import HTTPException
from typing import TYPE_CHECKING, override
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

import defusedxml.ElementTree
from defusedxml.common import DefusedXmlException

from plain_rss.domains.feeds.addresses import (
    FeedDiscovery,
    is_secure,
    secure_address,
    web_address,
)
from plain_rss.domains.feeds.models import FeedEntry, ParsedFeed, Subscription
from plain_rss.domains.feeds.parser import parse_feed
from plain_rss.domains.feeds.subscriptions import (
    SubscriptionRepository,
)

__all__ = [
    "FeedEntry",
    "FeedFetchError",
    "FeedFetcher",
    "ParsedFeed",
    "Subscription",
    "SubscriptionRepository",
    "is_web_url",
    "parse_feed",
]

if TYPE_CHECKING:
    from http.client import HTTPMessage
    from typing import IO

MAX_FEED_BYTES = 10_000_000
FETCH_TIMEOUT_SECONDS = 15
USER_AGENT = "Plain RSS/1.0"


class FeedFetchError(Exception):
    """Raise when a feed cannot be downloaded or parsed."""


class _SecureRedirects(HTTPRedirectHandler):
    """Refuse a redirect that leaves HTTPS before any request is sent to it."""

    # urllib sets the signature; an override is exempt from argument counts.
    @override
    def redirect_request(
        self,
        req: Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: HTTPMessage,
        newurl: str,
    ) -> Request | None:
        """Follow only redirects whose destination is an HTTPS address."""
        if not is_secure(newurl):
            reason = "The feed redirects to an insecure http:// address."
            raise HTTPError(newurl, code, reason, headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


urlopen = build_opener(_SecureRedirects()).open


def _request_headers(etag: str, modified: str) -> dict[str, str]:
    """Attach conditional headers from the last successful refresh."""
    headers = {"User-Agent": USER_AGENT}
    if etag:
        headers["If-None-Match"] = etag
    if modified:
        headers["If-Modified-Since"] = modified
    return headers


class FeedFetcher:
    """Download and parse RSS and Atom feeds."""

    @classmethod
    def fetch(cls, url: str, etag: str = "", modified: str = "") -> ParsedFeed:
        """Refresh a known feed using its publisher's validators."""
        return cls._download(url, etag, modified, discover=False)

    @classmethod
    def fetch_new(cls, url: str) -> ParsedFeed:
        """Fetch a subscription candidate, following one advertised feed."""
        return cls._download(url, "", "", discover=True)

    @classmethod
    def _download(
        cls, url: str, etag: str, modified: str, *, discover: bool
    ) -> ParsedFeed:
        """Read a bounded response on the caller's background thread."""
        if not is_web_url(url):
            msg = "Feed URLs must use http:// or https:// with a host."
            raise FeedFetchError(msg)
        # A feed saved with an http address is requested over HTTPS.
        url = secure_address(url)
        headers = _request_headers(etag, modified)
        try:
            request = Request(url, headers=headers)  # noqa: S310
            with urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
                payload = response.read(MAX_FEED_BYTES + 1)
                final_url = response.geturl()
                etag = response.headers.get("ETag", "")
                modified = response.headers.get("Last-Modified", "")
        except HTTPError as error:
            if error.code == HTTPStatus.NOT_MODIFIED and not discover:
                return ParsedFeed("", (), unchanged=True)
            raise FeedFetchError(str(error)) from error
        except (OSError, URLError, ValueError, HTTPException) as error:
            raise FeedFetchError(str(error)) from error
        if len(payload) > MAX_FEED_BYTES:
            msg = "The feed exceeds the download size limit."
            raise FeedFetchError(msg)
        try:
            parsed = parse_feed(payload, final_url)
        except (
            DefusedXmlException,
            defusedxml.ElementTree.ParseError,
            ValueError,
        ) as error:
            if not discover:
                msg = "The address did not return a valid RSS or Atom feed."
                raise FeedFetchError(msg) from error
        else:
            return replace(
                parsed, address=final_url, etag=etag, modified=modified
            )

        discovery = FeedDiscovery(final_url)
        discovery.feed(payload[:4_000_000].decode("utf-8", errors="replace"))
        if discovery.feed_url and discovery.feed_url != final_url:
            return cls.fetch(discovery.feed_url)
        msg = "No RSS or Atom feed was found at that address."
        raise FeedFetchError(msg)


def is_web_url(value: str) -> bool:
    """Return whether ``value`` is an HTTP(S) URL with a host."""
    return bool(web_address(value))
