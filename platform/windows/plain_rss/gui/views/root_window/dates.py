"""Date formatting shared by root-window panes."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from plain_rss.config.settings import DateFormat

UNKNOWN_PUBLICATION = "Unknown date"
ISO_DATE_LENGTH = 10
WEEK_SECONDS = 7 * 86400
_HOURS_PER_HALF_DAY = 12


def format_published(published: str | None, date_format: DateFormat) -> str:
    """Format an ISO publication value for a user-facing pane.

    - With ``relative_recent``, a date in the past week reads "3 hours ago".
    - Otherwise the date is written in the chosen order, with the time in
      the chosen clock when the value has one.
    """
    if published is None:
        return UNKNOWN_PUBLICATION
    try:
        stamp = datetime.fromisoformat(published)
    except ValueError:
        return UNKNOWN_PUBLICATION
    if date_format.relative_recent:
        recent = _relative(stamp)
        if recent is not None:
            return recent
    day = _date_text(stamp, date_format.order)
    if len(published) == ISO_DATE_LENGTH:
        return day
    return f"{day} {_time_text(stamp, date_format.clock)}"


def _relative(stamp: datetime) -> str | None:
    """Return "3 hours ago" for a time in the past week, else None."""
    seconds = (datetime.now().astimezone() - stamp.astimezone()).total_seconds()
    if not 0 <= seconds < WEEK_SECONDS:
        return None
    for unit, span in (("day", 86400), ("hour", 3600), ("minute", 60)):
        if seconds >= span:
            count = int(seconds // span)
            return f"{count} {unit}{'s' if count != 1 else ''} ago"
    return "Just now"


def _date_text(stamp: datetime, order: str) -> str:
    """Write the date month first, day first, or year first."""
    if order == "year":
        return f"{stamp:%Y-%m-%d}"
    if order == "day":
        return f"{stamp.day} {stamp:%b} {stamp:%Y}"
    return f"{stamp:%b} {stamp.day}, {stamp:%Y}"


def _time_text(stamp: datetime, clock: str) -> str:
    """Write the time on a 24-hour or 12-hour clock."""
    if clock == "24":
        return f"{stamp:%H:%M}"
    hour = stamp.hour % _HOURS_PER_HALF_DAY or _HOURS_PER_HALF_DAY
    period = "AM" if stamp.hour < _HOURS_PER_HALF_DAY else "PM"
    return f"{hour}:{stamp:%M} {period}"


def publication_sort_key(published: str | None) -> tuple[int, str]:
    """Return a chronological sort key for normalized publication values."""
    if published is None:
        return (0, "")
    return (1, published)
