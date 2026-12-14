"""Choose how article dates are written, with a live preview."""

from __future__ import annotations

from datetime import datetime, timedelta

from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QRadioButton,
    QWidget,
)

from plain_rss.config.settings import DateFormat
from plain_rss.gui.views.root_window.dates import format_published

# The fixed time every choice is shown on.
DATE_SAMPLE = datetime(2026, 7, 15, 14, 23).astimezone()
ORDER_LABELS = {
    "month": "Month first",
    "day": "Day first",
    "year": "Year first",
}
CLOCK_LABELS = {"12": "12-hour", "24": "24-hour"}


def describe(date_format: DateFormat) -> str:
    """Return how ``date_format`` writes a recent date and an older one."""
    older = format_published(DATE_SAMPLE.isoformat(), date_format)
    if not date_format.relative_recent:
        return older
    recent = datetime.now().astimezone() - timedelta(hours=3)
    return (
        f"{format_published(recent.isoformat(), date_format)}; older: {older}"
    )


class DateFormatDialog(QDialog):
    """Pick the date order, the clock, and relative recent dates."""

    def __init__(self, current: DateFormat, parent: QWidget | None) -> None:
        """Start from ``current`` and update the preview on every change."""
        super().__init__(parent)
        self.setWindowTitle("Date and Time Format")
        layout = QFormLayout(self)
        self.order = self._choices(
            layout, "Date order", ORDER_LABELS, current.order
        )
        self.clock = self._choices(layout, "Clock", CLOCK_LABELS, current.clock)
        self.relative = QCheckBox('Show the past week as "3 hours ago"')
        self.relative.setChecked(current.relative_recent)
        self.relative.toggled.connect(self._show_preview)
        layout.addRow(self.relative)
        self.preview = QLabel()
        self.preview.setObjectName("dateFormatPreview")
        layout.addRow("Preview", self.preview)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.Ok
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        self._show_preview()

    def _choices(
        self,
        layout: QFormLayout,
        label: str,
        names: dict[str, str],
        current: str,
    ) -> QButtonGroup:
        """Add one row of round buttons for ``names`` and return its group."""
        group = QButtonGroup(self)
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        for key, name in names.items():
            choice = QRadioButton(name)
            choice.setProperty("choice", key)
            choice.setChecked(key == current)
            group.addButton(choice)
            line.addWidget(choice)
        line.addStretch(1)
        if group.checkedButton() is None:
            group.buttons()[0].setChecked(True)
        group.buttonToggled.connect(self._show_preview)
        layout.addRow(label, row)
        return group

    def _show_preview(self) -> None:
        """Show the chosen format on a recent and an older date."""
        self.preview.setText(describe(self.date_format()))

    def date_format(self) -> DateFormat:
        """Return the choices as a DateFormat."""
        return DateFormat(
            order=_chosen(self.order),
            clock=_chosen(self.clock),
            relative_recent=self.relative.isChecked(),
        )


def _chosen(group: QButtonGroup) -> str:
    """Return the key of the checked button in ``group``."""
    button = group.checkedButton()
    return str(button.property("choice")) if button else ""
