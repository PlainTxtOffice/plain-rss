"""Check that the sidebar follows the Windows light or dark theme."""

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from plain_rss.config.settings import SettingsRepository
from plain_rss.domains.feeds.rss import FeedFetcher, SubscriptionRepository
from plain_rss.domains.library.reader import Library
from plain_rss.domains.library.store import open_library
from plain_rss.gui.views.root_window.theme import (
    DARK,
    LIGHT,
    SidebarColors,
    sidebar_colors,
    sidebar_style,
)
from plain_rss.gui.views.root_window.window import RootWindow


def _luminance(color: str) -> float:
    channels = []
    for start in (1, 3, 5):
        value = int(color[start : start + 2], 16) / 255
        channels.append(
            value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
        )
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast(first: str, second: str) -> float:
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def test_each_theme_has_its_own_colors() -> None:
    assert sidebar_colors(dark=True) is DARK
    assert sidebar_colors(dark=False) is LIGHT
    assert _luminance(LIGHT.background) > _luminance(DARK.background)


@pytest.mark.parametrize("colors", [DARK, LIGHT], ids=["dark", "light"])
def test_sidebar_text_is_readable(colors: SidebarColors) -> None:
    assert _contrast(colors.text, colors.background) >= 4.5
    assert _contrast(colors.muted, colors.background) >= 4.5
    assert _contrast(colors.selected_text, colors.selected_background) >= 4.5


def test_style_uses_the_theme_background() -> None:
    assert LIGHT.background in sidebar_style(LIGHT)
    assert DARK.background not in sidebar_style(LIGHT)


def test_window_switches_the_sidebar_theme(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = Library(open_library(tmp_path / "library.sqlite3"))
    window = RootWindow(
        SubscriptionRepository(tmp_path / "legacy.json"),
        SettingsRepository(tmp_path / "settings.json"),
        FeedFetcher(),
        library,
    )
    pane = window._subscriptions_pane

    window.workspace.apply_theme(dark=False)
    assert pane.colors is LIGHT
    assert LIGHT.background in window.workspace.styleSheet()

    window.workspace.apply_theme(dark=True)
    assert pane.colors is DARK
    assert DARK.background in window.workspace.styleSheet()
    pane.grab()  # Paints the rows in the dark colors.
    window.close()
    app.processEvents()
    library.db.close()
