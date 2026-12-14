"""Place each subscription in a folder or a built-in sidebar group."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from plain_rss.domains.feeds.addresses import is_youtube_feed

if TYPE_CHECKING:
    from collections.abc import Iterable

    from plain_rss.domains.library.reader import Feed

UNFILED: Final = "unfiled"
PODCASTS: Final = "podcasts"
YOUTUBE: Final = "youtube"
# Scope keys of the built-in groups and their sidebar labels, in list order.
BUILT_IN: Final = {
    UNFILED: "Unfiled",
    PODCASTS: "Podcasts",
    YOUTUBE: "YouTube",
}


def built_in(feed: Feed) -> str:
    """Return the built-in group a subscription without a folder belongs to."""
    if is_youtube_feed(feed.url):
        return YOUTUBE
    return PODCASTS if feed.podcast else UNFILED


def _namesake(feed: Feed, folders: Iterable[str]) -> str:
    """Return the user's folder named like the feed's built-in group."""
    key = built_in(feed)
    if key == UNFILED:
        return ""
    wanted = BUILT_IN[key].casefold()
    return next((name for name in folders if name.casefold() == wanted), "")


def section(feed: Feed, folders: Iterable[str]) -> str:
    """Return the scope key of the folder or group that lists a subscription.

    - A subscription in one of the user's folders stays there.
    - A folder the user already named Podcasts or YouTube stands in for the
      built-in group, so the sidebar never shows the same name twice.
    """
    folders = list(folders)
    filed = (feed.folder or "").casefold()
    name = next((n for n in folders if n.casefold() == filed), "") or _namesake(
        feed, folders
    )
    return f"folder:{name}" if name else built_in(feed)


def export_name(feed: Feed, folders: Iterable[str]) -> str:
    """Return the OPML folder name for a subscription, or "" for Unfiled."""
    key = section(feed, folders)
    if key.startswith("folder:"):
        return key.removeprefix("folder:")
    return "" if key == UNFILED else BUILT_IN[key]


def no_folder_name(feed: Feed, folders: Iterable[str]) -> str:
    """Return the Move feed choice that takes a subscription out of folders.

    - Returns "" when the user's own folder stands in for the group, because
      choosing that folder already says the same thing.
    """
    return "" if _namesake(feed, folders) else BUILT_IN[built_in(feed)]


def drop_folder(feed: Feed, target: str, folders: Iterable[str]) -> str | None:
    """Return the folder a subscription dragged onto ``target`` is filed in.

    - ``target`` is the scope key of the folder or group row it was dropped
      on. Returns "" to take it out of folders, or None when it cannot go
      there or is already listed there.
    - A group only takes subscriptions of its own kind, so a podcast can be
      dropped on Podcasts but not on Unfiled or YouTube.
    """
    folders = list(folders)
    if target == section(feed, folders):
        return None
    if target.startswith("folder:"):
        name = target.removeprefix("folder:")
        return name if name in folders else None
    if target == built_in(feed) and not _namesake(feed, folders):
        return ""
    return None
