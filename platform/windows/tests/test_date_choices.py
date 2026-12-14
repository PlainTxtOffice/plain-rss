"""Check the Date and Time Format window and how saved dates load."""

import os
from datetime import datetime, timedelta

import pytest
from PySide6.QtWidgets import QApplication, QDialog

from plain_rss.config.settings import DateFormat, ReaderSettings, parse_date_format
from plain_rss.gui.views.root_window.dates import format_published
from plain_rss.gui.views.settings import date_format_dialog
from plain_rss.gui.views.settings.date_format_dialog import (
    DateFormatDialog,
    describe,
)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


STAMP = "2026-07-15T14:23:00+00:00"


@pytest.mark.parametrize(
    ("date_format", "expected"),
    [
        (DateFormat("month", "12"), "Jul 15, 2026 2:23 PM"),
        (DateFormat("day", "12"), "15 Jul 2026 2:23 PM"),
        (DateFormat("year", "12"), "2026-07-15 2:23 PM"),
        (DateFormat("day", "24"), "15 Jul 2026 14:23"),
        (DateFormat("year", "24", relative_recent=True), "2026-07-15 14:23"),
    ],
)
def test_order_and_clock_combine(date_format: DateFormat, expected: str) -> None:
    assert format_published(STAMP, date_format) == expected


def test_recent_dates_read_as_hours_ago() -> None:
    recent = (datetime.now().astimezone() - timedelta(hours=3)).isoformat()
    assert format_published(recent, DateFormat(relative_recent=True)) == "3 hours ago"
    assert "ago" not in format_published(recent, DateFormat())


def test_date_only_values_have_no_time() -> None:
    assert format_published("2026-07-15", DateFormat("day", "24")) == "15 Jul 2026"


@pytest.mark.parametrize(
    ("old", "expected"),
    [
        ("month_day_12_hour", DateFormat("month", "12")),
        ("month_day_24_hour", DateFormat("month", "24")),
        ("day_month_24_hour", DateFormat("day", "24")),
        ("iso_24_hour", DateFormat("year", "24")),
        ("relative_then_date", DateFormat("month", "12", relative_recent=True)),
        ("relative", DateFormat("month", "12", relative_recent=True)),
        ("date_time", DateFormat()),
        ("sideways", DateFormat()),
        (None, DateFormat()),
    ],
)
def test_older_saves_convert(old: object, expected: DateFormat) -> None:
    assert parse_date_format(None, old) == expected


def test_new_save_wins_and_bad_parts_fall_back() -> None:
    saved = {"order": "year", "clock": "noon", "relative_recent": True}
    assert parse_date_format(saved, "day_month_24_hour") == DateFormat(
        "year", "12", relative_recent=True
    )


def test_window_previews_and_returns_the_choice(qapp: QApplication) -> None:
    window = DateFormatDialog(DateFormat(), None)
    assert window.preview.text() == "Jul 15, 2026 2:23 PM"
    next(b for b in window.order.buttons() if b.text() == "Day first").click()
    next(b for b in window.clock.buttons() if b.text() == "24-hour").click()
    assert window.preview.text() == "15 Jul 2026 14:23"
    window.relative.setChecked(True)
    assert window.preview.text().startswith("3 hours ago; older: 15 Jul")
    assert window.date_format() == DateFormat("day", "24", relative_recent=True)


def test_settings_keeps_the_choice_until_ok(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    from plain_rss.gui.views.settings.settings_dialog import SettingsDialog

    picked = DateFormat("year", "24")

    def accept(window: DateFormatDialog) -> int:
        window.date_format = lambda: picked  # type: ignore[method-assign]
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(DateFormatDialog, "exec", accept)
    dialog = SettingsDialog(ReaderSettings(), None)  # type: ignore[arg-type]
    assert dialog.dates.text() == describe(DateFormat())
    dialog.findChild(object, "settingsDateFormatButton").click()
    assert dialog.dates.text() == "2026-07-15 14:23"
    assert dialog.settings().date_format == picked


def test_sample_is_the_documented_time() -> None:
    assert date_format_dialog.DATE_SAMPLE.strftime("%Y-%m-%d %H:%M") == (
        "2026-07-15 14:23"
    )


def test_sorting_labels_say_what_they_order(qapp: QApplication) -> None:
    from PySide6.QtWidgets import QFormLayout, QLabel

    from plain_rss.gui.views.settings.settings_dialog import SettingsDialog

    dialog = SettingsDialog(ReaderSettings(), None)  # type: ignore[arg-type]
    form = dialog.layout()
    assert isinstance(form, QFormLayout)

    def label_for(field: object) -> str:
        label = form.labelForField(field)
        assert isinstance(label, QLabel)
        return label.text()

    assert label_for(dialog.articles) == "Article list order"
    assert label_for(dialog.feeds) == "Sidebar feed order"
