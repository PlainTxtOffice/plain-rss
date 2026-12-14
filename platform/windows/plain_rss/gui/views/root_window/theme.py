"""Choose the sidebar's colors to match the Windows light or dark theme."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication


@dataclass(frozen=True)
class SidebarColors:
    """Colors of the sidebar panel, its rows and the marks drawn on them."""

    background: str
    text: str
    # Section labels, folder arrows and icons, and unread counts.
    muted: str
    selected_text: str
    selected_background: str
    hover_background: str
    focus_border: str
    # A selected folder's icon and the dot of a feed with unread articles.
    accent: str
    # The dot of a feed with nothing unread.
    quiet_dot: str
    add_button_focus: str
    # The text of a button that can't be used right now, such as Load
    # images when an article has none; dimmer, but still readable.
    disabled_text: str
    # The YouTube and Podcasts group icons, always in their own colors.
    youtube_icon: str
    podcast_icon: str


DARK = SidebarColors(
    background="#2b2d31",
    text="#f4f1ea",
    muted="#bdb9b2",
    selected_text="#ffffff",
    selected_background="#474548",
    hover_background="#383a3e",
    focus_border="#f5ac73",
    accent="#f39a55",
    quiet_dot="#6f6d6a",
    add_button_focus="#ffffff",
    disabled_text="#a3a3a3",
    youtube_icon="#ff6b6b",
    podcast_icon="#c39bff",
)

# Text colors keep a contrast of at least 4.5 to 1 on the light background.
LIGHT = SidebarColors(
    background="#ebebef",
    text="#1f1f22",
    muted="#5c5a57",
    selected_text="#111113",
    selected_background="#d8d7dc",
    hover_background="#e1e0e5",
    focus_border="#c9681f",
    accent="#d9772e",
    quiet_dot="#a9a7a3",
    add_button_focus="#1f1f22",
    disabled_text="#6b6b6b",
    youtube_icon="#c4161c",
    podcast_icon="#7a3cc4",
)


def is_dark() -> bool:
    """Return whether Windows is set to the dark app theme."""
    application = QGuiApplication.instance()
    if not isinstance(application, QGuiApplication):
        return False
    scheme = application.styleHints().colorScheme()
    return scheme == Qt.ColorScheme.Dark


def sidebar_colors(dark: bool | None = None) -> SidebarColors:  # noqa: FBT001
    """Return the sidebar colors for a theme, or for the current one."""
    if dark is None:
        dark = is_dark()
    return DARK if dark else LIGHT


def sidebar_style(colors: SidebarColors) -> str:
    """Return the style sheet rules for the sidebar panel and its rows."""
    return f"""
QFrame#rail {{ background: {colors.background}; border-radius: 10px; }}
QToolButton:disabled {{ color: {colors.disabled_text}; }}
QLabel#brand {{ color: {colors.text}; font-size: 20px; font-weight: 650; }}
QListWidget#navigation {{
    background: transparent;
    border: 0;
    color: {colors.text};
    outline: 0;
}}
QListWidget#navigation::item {{
    padding: 6px 9px;
    border: 2px solid transparent;
    border-radius: 5px;
}}
QListWidget#navigation::item:disabled {{
    color: {colors.muted}; padding-top: 14px;
}}
QListWidget#navigation::item:selected {{
    color: {colors.selected_text};
    background: {colors.selected_background};
    border-left-color: #f08a3c;
}}
QListWidget#navigation::item:hover:!selected {{
    background: {colors.hover_background};
}}
QListWidget#navigation::item:focus {{
    border: 2px solid {colors.focus_border};
}}
QPushButton#subscribe:focus {{ border: 2px solid {colors.add_button_focus}; }}
"""


def apply_appearance(appearance: str) -> None:
    """Show the app light, dark, or in the Windows mode ("system").

    The window recolors itself when the scheme changes, so this is the only
    call a settings change needs.
    """
    application = QGuiApplication.instance()
    if not isinstance(application, QGuiApplication):
        return
    scheme = {
        "light": Qt.ColorScheme.Light,
        "dark": Qt.ColorScheme.Dark,
    }.get(appearance, Qt.ColorScheme.Unknown)
    application.styleHints().setColorScheme(scheme)
