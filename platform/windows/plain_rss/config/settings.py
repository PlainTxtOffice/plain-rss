"""Persistent user preferences for the RSS reader."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Final, Literal

LOGGER = logging.getLogger(__name__)
SETTINGS_SCHEMA_VERSION: Final = 1
ARTICLE_COLUMNS: Final = ("article", "published")
RETENTION_LIMITS = (50, 100, 200, 500, 1000)
FEED_ORDERS = ("Title", "Unread count", "Recently refreshed")
# "system" follows the Windows light or dark mode.
APPEARANCES: Final = ("system", "light", "dark")
DATE_ORDERS: Final = ("month", "day", "year")
CLOCKS: Final = ("12", "24")
# Formats saved by version 1.1.2 and earlier, as (order, clock, relative).
_OLD_DATE_FORMATS: Final[dict[str, tuple[str, str, bool]]] = {
    "month_day_12_hour": ("month", "12", False),
    "month_day_24_hour": ("month", "24", False),
    "day_month_24_hour": ("day", "24", False),
    "iso_24_hour": ("year", "24", False),
    "relative_then_date": ("month", "12", True),
    "relative": ("month", "12", True),
    "date": ("month", "12", False),
    "date_time": ("month", "12", False),
}
type SortOrder = Literal["ascending", "descending"]


@dataclass(frozen=True, slots=True)
class ArticleListSettings:
    """Store the Article list pane's layout preferences."""

    column_order: tuple[str, ...] = ARTICLE_COLUMNS
    sort_column: str = "published"
    sort_order: SortOrder = "descending"


@dataclass(frozen=True, slots=True)
class DateFormat:
    """How article dates are written.

    - ``order``: "month" (Jul 15, 2026), "day" (15 Jul 2026), or "year"
      (2026-07-15).
    - ``clock``: "12" (2:23 PM) or "24" (14:23).
    - ``relative_recent``: write the past week as "3 hours ago".
    """

    order: str = "month"
    clock: str = "12"
    relative_recent: bool = False


@dataclass(frozen=True, slots=True)
class ReaderSettings:
    """Store versioned user preferences for the RSS reader."""

    last_auto_refresh: int = 0
    retention: int = 200
    refresh_on_open: bool = True
    feed_order: str = "Title"
    unread_first: bool = False
    schema_version: int = SETTINGS_SCHEMA_VERSION
    article_list: ArticleListSettings = field(
        default_factory=ArticleListSettings,
    )
    date_format: DateFormat = field(default_factory=DateFormat)
    # Sidebar scope keys of the folders shown collapsed, such as "folder:News".
    collapsed_folders: tuple[str, ...] = ()
    # Whether the sidebar lists folders and built-in groups without feeds.
    show_empty_folders: bool = True
    # One of APPEARANCES: follow Windows, or always light or dark.
    appearance: str = "system"


class SettingsRepository:
    """Load and save reader preferences in a local JSON file."""

    def __init__(self, path: Path) -> None:
        """Initialize the repository at ``path``."""
        self._path = path

    def load(self) -> ReaderSettings:
        """Load valid preferences, falling back to defaults when needed."""
        if not self._path.exists():
            return ReaderSettings()

        try:
            raw_settings = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            LOGGER.warning("Could not load settings: %s", error)
            return ReaderSettings()
        return _parse_settings(raw_settings)

    def save(self, settings: ReaderSettings) -> None:
        """Write preferences atomically to disk."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        contents = json.dumps(asdict(settings), indent=2, sort_keys=True)
        temporary_path = _write_temporary_contents(self._path, contents)
        try:
            temporary_path.replace(self._path)
        except OSError:
            temporary_path.unlink(missing_ok=True)
            raise


def _parse_settings(raw_settings: object) -> ReaderSettings:
    """Return validated settings from decoded JSON data."""
    if not isinstance(raw_settings, dict):
        LOGGER.warning("Settings file did not contain an object.")
        return ReaderSettings()

    schema_version = raw_settings.get("schema_version")
    if schema_version != SETTINGS_SCHEMA_VERSION:
        LOGGER.warning("Settings file uses an unsupported schema version.")
        return ReaderSettings()

    raw_article_list = raw_settings.get("article_list")
    if not isinstance(raw_article_list, dict):
        raw_article_list = {}

    return ReaderSettings(
        last_auto_refresh=raw_settings["last_auto_refresh"]
        if type(raw_settings.get("last_auto_refresh")) is int
        else 0,
        retention=raw_settings["retention"]
        if raw_settings.get("retention") in RETENTION_LIMITS
        else 200,
        refresh_on_open=raw_settings.get("refresh_on_open") is not False,
        unread_first=raw_settings.get("unread_first") is True,
        feed_order=raw_settings["feed_order"]
        if raw_settings.get("feed_order") in FEED_ORDERS
        else "Title",
        article_list=ArticleListSettings(
            column_order=_normalize_column_order(
                raw_article_list.get("column_order"),
            ),
            sort_column=_normalize_sort_column(
                raw_article_list.get("sort_column"),
            ),
            sort_order=_normalize_sort_order(
                raw_article_list.get("sort_order"),
            ),
        ),
        date_format=parse_date_format(
            raw_settings.get("date_format"),
            raw_settings.get("date_display_format"),
        ),
        collapsed_folders=_normalize_collapsed_folders(
            raw_settings.get("collapsed_folders"),
        ),
        show_empty_folders=raw_settings.get("show_empty_folders") is not False,
        appearance=raw_settings["appearance"]
        if raw_settings.get("appearance") in APPEARANCES
        else "system",
    )


def _normalize_collapsed_folders(raw_folders: object) -> tuple[str, ...]:
    """Return the stored collapsed-folder keys, dropping anything else."""
    if not isinstance(raw_folders, list):
        return ()
    return tuple(
        dict.fromkeys(
            key
            for key in raw_folders
            if isinstance(key, str)
            and (
                key in {"unfiled", "podcasts", "youtube"}
                or key.startswith("folder:")
            )
        )
    )


def _normalize_column_order(raw_order: object) -> tuple[str, ...]:
    """Return the known article columns in a complete visual order."""
    if not isinstance(raw_order, list):
        return ARTICLE_COLUMNS

    column_order = tuple(
        column
        for column in raw_order
        if isinstance(column, str) and column in ARTICLE_COLUMNS
    )
    if len(column_order) != len(set(column_order)):
        return ARTICLE_COLUMNS

    return column_order + tuple(
        column for column in ARTICLE_COLUMNS if column not in column_order
    )


def _normalize_sort_column(raw_column: object) -> str:
    """Return a known article-list column for sorting."""
    if isinstance(raw_column, str) and raw_column in ARTICLE_COLUMNS:
        return raw_column
    return ArticleListSettings().sort_column


def _normalize_sort_order(raw_order: object) -> SortOrder:
    """Return a supported article-list sort direction."""
    if raw_order == "ascending":
        return "ascending"
    if raw_order == "descending":
        return "descending"
    return ArticleListSettings().sort_order


def parse_date_format(
    raw_format: object, old_format: object = None
) -> DateFormat:
    """Return the saved date format, or one converted from an older save.

    - ``raw_format`` is the saved ``date_format`` object.
    - ``old_format`` is the single ``date_display_format`` name saved by
      version 1.1.2 and earlier, used when there is no ``date_format``.
    - Unknown parts fall back to the defaults.
    """
    default = DateFormat()
    if not isinstance(raw_format, dict):
        old = (
            _OLD_DATE_FORMATS.get(old_format)
            if isinstance(old_format, str)
            else None
        )
        if old is None:
            return default
        return DateFormat(order=old[0], clock=old[1], relative_recent=old[2])
    order = raw_format.get("order")
    clock = raw_format.get("clock")
    return DateFormat(
        order=order if order in DATE_ORDERS else default.order,
        clock=clock if clock in CLOCKS else default.clock,
        relative_recent=raw_format.get("relative_recent") is True,
    )


def _write_temporary_contents(path: Path, contents: str) -> Path:
    """Write and flush JSON beside its final destination."""
    with NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as temporary_file:
        temporary_path = Path(temporary_file.name)
        temporary_file.write(f"{contents}\n")
        temporary_file.flush()
        os.fsync(temporary_file.fileno())
    return temporary_path
