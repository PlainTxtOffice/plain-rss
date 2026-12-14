"""Qt application composition root."""

from __future__ import annotations

import ctypes
import sqlite3
import sys
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from plain_rss.config.path_handler import ASSETS_DIR, DATA_DIR
from plain_rss.domains.library.reader import Library
from plain_rss.domains.library.store import open_library
from plain_rss.gui.views.root_window.window import RootWindow

if TYPE_CHECKING:
    from plain_rss.config.settings import SettingsRepository
    from plain_rss.domains.feeds.rss import FeedFetcher, SubscriptionRepository

APP_ICON_PATH = ASSETS_DIR / "plain_rss.ico"
# Windows groups taskbar buttons by this ID; without it, a source run shows
# the Python interpreter's icon instead of the app icon.
APP_USER_MODEL_ID = "PlainRSS.PlainRSS"


def _open_saved_library(
    legacy: SubscriptionRepository,
) -> tuple[Library, bool] | None:
    """Offer retry or an explicit temporary session if storage cannot open."""
    while True:
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            return Library(
                open_library(DATA_DIR / "library.sqlite3", legacy)
            ), False
        except (sqlite3.Error, OSError, ValueError) as error:
            prompt = QMessageBox()
            prompt.setWindowTitle("Your library could not be opened")
            prompt.setText(
                "Retry opening your saved library or continue with a "
                "temporary library for this session."
            )
            prompt.setDetailedText(str(error))
            retry = prompt.addButton(QMessageBox.StandardButton.Retry)
            temporary = prompt.addButton(
                "Continue without saving articles",
                QMessageBox.ButtonRole.ActionRole,
            )
            prompt.addButton(QMessageBox.StandardButton.Close)
            prompt.exec()
            if prompt.clickedButton() == temporary:
                return Library(open_library(":memory:")), True
            if prompt.clickedButton() != retry:
                return None


def turn_off_glitchy_effects(application: QApplication) -> None:
    """Turn off Qt effects that flicker with the Windows 11 style.

    Qt's dropdown slide animation makes a closing list's items slide over
    the rows below for a few frames, which looks like the dialog redrawing.
    """
    application.setEffectEnabled(Qt.UIEffect.UI_AnimateCombo, enable=False)


def run_app(
    subscription_repository: SubscriptionRepository,
    settings_repository: SettingsRepository,
    feed_service: FeedFetcher,
) -> int:
    """Create and run the desktop RSS reader."""
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            APP_USER_MODEL_ID,
        )
    application = QApplication([])
    application.setApplicationName("PlainRSS")
    turn_off_glitchy_effects(application)
    application.setFont(
        QFont("Segoe UI", max(10, application.font().pointSize()))
    )
    application.setWindowIcon(QIcon(str(APP_ICON_PATH)))
    opened = _open_saved_library(subscription_repository)
    if opened is None:
        return 1
    library, temporary = opened
    window = RootWindow(
        subscription_repository,
        settings_repository,
        feed_service,
        library,
    )
    if temporary:
        window.setWindowTitle("PlainRSS — Temporary library")

    def foreground(state: Qt.ApplicationState) -> None:
        """Refresh on activation and revoke images when focus leaves the app."""
        if state == Qt.ApplicationState.ApplicationActive:
            window.refresh_if_stale()
        else:
            window.backgrounded()

    application.applicationStateChanged.connect(foreground)
    window.show()
    QTimer.singleShot(0, window.refresh_if_stale)
    try:
        return application.exec()
    finally:
        library.db.close()
