"""Check the article panel's Refresh button shown as an icon."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication

from plain_rss.gui.views.root_window.layout import (
    ICON_FONTS,
    REFRESH_GLYPH,
    icon_tool,
)


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_icon_button_names_and_runs_its_action(qapp: QApplication) -> None:
    action = QAction("Refresh")
    action.setShortcut(QKeySequence(QKeySequence.StandardKey.Refresh))
    runs: list[bool] = []
    action.triggered.connect(lambda: runs.append(True))

    button = icon_tool(action, REFRESH_GLYPH)
    assert button.text() == REFRESH_GLYPH
    assert button.font().families()[:2] == list(ICON_FONTS)
    assert button.accessibleName() == "Refresh"
    assert button.toolTip() == "Refresh (F5)"

    button.click()
    assert runs == [True]

    action.setEnabled(False)
    assert not button.isEnabled()
