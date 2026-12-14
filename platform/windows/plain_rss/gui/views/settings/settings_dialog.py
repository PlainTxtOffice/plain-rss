"""Edit desktop display, refresh, ordering and retention preferences."""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QWidget,
)

from plain_rss.config.settings import (
    FEED_ORDERS,
    RETENTION_LIMITS,
    DateFormat,
    ReaderSettings,
)
from plain_rss.gui import about, feedback
from plain_rss.gui.feedback import app_version
from plain_rss.gui.views.settings.date_format_dialog import (
    DateFormatDialog,
    describe,
)

_APPEARANCE_LABELS = {
    "system": "System",
    "light": "Light",
    "dark": "Dark",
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
        self._add_appearance_row(layout, settings.appearance)
        self._add_dates_row(layout, settings.date_format)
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
        layout.addRow("Article list order", self.articles)
        self.feeds = QComboBox()
        self.feeds.addItems(FEED_ORDERS)
        self.feeds.setCurrentText(settings.feed_order)
        layout.addRow("Sidebar feed order", self.feeds)
        self.empty_folders = QCheckBox("Show empty folders")
        self.empty_folders.setToolTip(
            "List Unfiled, Podcasts, YouTube and your own folders even when "
            "they hold no feeds."
        )
        self.empty_folders.setChecked(settings.show_empty_folders)
        layout.addRow(self.empty_folders)
        self.auto_refresh = QCheckBox("Refresh on opening or returning")
        self.auto_refresh.setChecked(settings.refresh_on_open)
        layout.addRow(self.auto_refresh)
        self.limit = QComboBox()
        self.limit.addItems([str(limit) for limit in RETENTION_LIMITS])
        self.limit.setCurrentText(str(settings.retention))
        layout.addRow("Unstarred articles per feed", self.limit)
        note = QLabel(
            "New feeds use this limit on refresh. "
            "Starred articles are always kept."
        )
        note.setWordWrap(True)
        layout.addRow(note)
        cleanup = QPushButton("Apply limit to existing articles…")
        cleanup.clicked.connect(self._request_cleanup)
        layout.addRow(_left(cleanup))
        self._add_app_rows(layout)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.Ok
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _add_appearance_row(self, layout: QFormLayout, current: str) -> None:
        """Offer System, Light, and Dark as one row of round buttons."""
        # Round buttons, not a dropdown: an open list covered the dropdowns
        # below, and its choices seemed to change their values.
        self.appearance = QButtonGroup(self)
        appearance_row = []
        for key, label in _APPEARANCE_LABELS.items():
            choice = QRadioButton(label)
            choice.setObjectName(f"appearance_{key}")
            choice.setProperty("appearance", key)
            choice.setChecked(key == current)
            self.appearance.addButton(choice)
            appearance_row.append(choice)
        if self.appearance.checkedButton() is None:
            appearance_row[0].setChecked(True)
        layout.addRow("Appearance", _left(*appearance_row))

    def _add_dates_row(self, layout: QFormLayout, current: DateFormat) -> None:
        """Show how dates look, with a button that opens the date window."""
        self.date_format = current
        self.dates = QLabel(describe(current))
        self.dates.setObjectName("settingsDateExample")
        change = QPushButton("Date and Time Format…")
        change.setObjectName("settingsDateFormatButton")
        change.clicked.connect(self._choose_date_format)
        layout.addRow("Article dates", _left(self.dates, change))

    def _choose_date_format(self) -> None:
        """Open the date window and keep its choice until OK or Cancel."""
        window = DateFormatDialog(self.date_format, self)
        if window.exec() == QDialog.DialogCode.Accepted:
            self.date_format = window.date_format()
            self.dates.setText(describe(self.date_format))

    def _add_app_rows(self, layout: QFormLayout) -> None:
        """Add the version, then Send Feedback and About, as settings end."""
        self.version = QLabel(f"PlainRSS {app_version('plain-rss')}")
        self.version.setObjectName("settingsVersion")
        send_feedback = QPushButton("Send Feedback…")
        send_feedback.setObjectName("settingsFeedbackButton")
        send_feedback.clicked.connect(
            lambda: feedback.show_feedback_dialog(self, "PlainRSS", "plain-rss")
        )
        about_button = QPushButton("About PlainRSS…")
        about_button.setObjectName("settingsAboutButton")
        about_button.clicked.connect(
            lambda: about.show_about_dialog(self, "PlainRSS", "plain-rss")
        )
        layout.addRow(_left(self.version))
        layout.addRow(_left(send_feedback, about_button))

    def _appearance(self) -> str:
        """Return the chosen appearance key, "system" if none is chosen."""
        chosen = self.appearance.checkedButton()
        return str(chosen.property("appearance")) if chosen else "system"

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
            date_format=self.date_format,
            feed_order=self.feeds.currentText(),
            retention=int(self.limit.currentText()),
            refresh_on_open=self.auto_refresh.isChecked(),
            unread_first=order == "Unread first",
            show_empty_folders=self.empty_folders.isChecked(),
            appearance=self._appearance(),
            article_list=layout,
        )


def _left(*widgets: QWidget) -> QWidget:
    """Return ``widgets`` in a row at their natural width, aligned left."""
    row = QWidget()
    line = QHBoxLayout(row)
    line.setContentsMargins(0, 0, 0, 0)
    for widget in widgets:
        line.addWidget(widget)
    line.addStretch(1)
    return row
