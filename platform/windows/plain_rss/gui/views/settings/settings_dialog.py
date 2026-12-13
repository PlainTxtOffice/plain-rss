"""Edit desktop display, refresh, ordering and retention preferences."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QPushButton,
)

from plain_rss.config.settings import (
    FEED_ORDERS,
    RETENTION_LIMITS,
    ReaderSettings,
    normalize_date_display_format,
)
from plain_rss.gui.feedback import app_version

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget

_DATE_LABELS = {
    "month_day_12_hour": "Jul 15, 2026 2:23 PM",
    "month_day_24_hour": "Jul 15, 2026 14:23",
    "day_month_24_hour": "15 Jul 2026 14:23",
    "iso_24_hour": "2026-07-15 14:23",
    "relative_then_date": "Relative, then date",
    "relative": "Relative",
    "date": "Date",
    "date_time": "Date and time",
}
_ORDERS = ("Newest first", "Oldest first", "Title", "Unread first")


class SettingsDialog(QDialog):
    """Present saved preferences and a separately confirmed cleanup command."""

    def __init__(self, settings: ReaderSettings, parent: QWidget) -> None:
        """Populate controls from the reader's current preferences."""
        super().__init__(parent)
        self.setWindowTitle("Reader settings")
        self.setMinimumWidth(390)
        self.original = settings
        self.apply_existing = False
        layout = QFormLayout(self)
        self.dates = QComboBox()
        for key, label in _DATE_LABELS.items():
            self.dates.addItem(label, key)
        self.dates.setCurrentIndex(
            self.dates.findData(settings.date_display_format)
        )
        layout.addRow("Article dates", self.dates)
        self.articles = QComboBox()
        self.articles.addItems(_ORDERS)
        layout_settings = settings.article_list
        self._original_order = (
            "Unread first"
            if settings.unread_first
            else (
                "Title"
                if layout_settings.sort_column == "article"
                else "Oldest first"
                if layout_settings.sort_order == "ascending"
                else "Newest first"
            )
        )
        self.articles.setCurrentText(self._original_order)
        layout.addRow("Article sorting", self.articles)
        self.feeds = QComboBox()
        self.feeds.addItems(FEED_ORDERS)
        self.feeds.setCurrentText(settings.feed_order)
        layout.addRow("Feed sorting", self.feeds)
        self.empty_folders = QCheckBox("Show empty folders")
        self.empty_folders.setToolTip(
            "List Unfiled, Podcasts, YouTube and your own folders even when "
            "they hold no feeds."
        )
        self.empty_folders.setChecked(settings.show_empty_folders)
        layout.addRow(self.empty_folders)
        self.limit = QComboBox()
        self.limit.addItems([str(limit) for limit in RETENTION_LIMITS])
        self.limit.setCurrentText(str(settings.retention))
        layout.addRow("Unstarred articles per feed", self.limit)
        self.auto_refresh = QCheckBox("Refresh on opening or returning")
        self.auto_refresh.setChecked(settings.refresh_on_open)
        layout.addRow(self.auto_refresh)
        note = QLabel(
            "New feeds use this limit on refresh. "
            "Starred articles are always kept."
        )
        note.setWordWrap(True)
        layout.addRow(note)
        cleanup = QPushButton("Apply limit to existing articles…")
        cleanup.clicked.connect(self._request_cleanup)
        layout.addRow(cleanup)
        self.version = QLabel(app_version("plain-rss"))
        layout.addRow("Version", self.version)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.Ok
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _request_cleanup(self) -> None:
        """Return the selected limit for the caller's confirmation prompt."""
        self.apply_existing = True
        self.accept()

    def settings(self) -> ReaderSettings:
        """Collect choices while retaining desktop header customizations."""
        order = self.articles.currentText()
        layout = self.original.article_list
        if self._original_order != order:
            layout = replace(
                layout,
                sort_column="article" if order == "Title" else "published",
                sort_order="ascending"
                if order in {"Title", "Oldest first"}
                else "descending",
            )
        return replace(
            self.original,
            date_display_format=normalize_date_display_format(
                self.dates.currentData()
            ),
            feed_order=self.feeds.currentText(),
            retention=int(self.limit.currentText()),
            refresh_on_open=self.auto_refresh.isChecked(),
            unread_first=order == "Unread first",
            show_empty_folders=self.empty_folders.isChecked(),
            article_list=layout,
        )
