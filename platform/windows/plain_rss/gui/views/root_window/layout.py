"""Assemble a resizable desktop reading workspace with native palette colors."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QFont, QGuiApplication, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from plain_rss.config.path_handler import ASSETS_DIR
from plain_rss.gui.views.root_window.theme import sidebar_colors, sidebar_style

# The sidebar's own rules come from theme.sidebar_style, which follows the
# Windows light or dark theme.
_STYLE = """
QPushButton#subscribe {
    color: #242427;
    background: #f39a55;
    border: 0;
    border-radius: 6px;
    padding: 8px;
    font-weight: bold;
}
QPushButton#subscribe:hover { background: #ffb278; }
QFrame#panel {
    background: palette(base);
    border: 1px solid palette(midlight);
    border-radius: 10px;
}
QLabel#heading { font-weight: 650; font-size: 20px; }
QLabel#count { color: palette(text); }
QTreeWidget, QTextBrowser { background: palette(base); border: 0; }
/* The whole row is highlighted, so no extra frame around one cell. */
QTreeWidget { outline: 0; }
QTreeWidget::item { padding: 8px 4px; }
QHeaderView::section {
    padding: 5px;
    border: 0;
    background: palette(alternate-base);
    color: palette(text);
}
QLineEdit#search {
    border: 1px solid palette(mid);
    border-radius: 6px;
    padding: 7px 10px;
}
QLineEdit#search:focus { border: 2px solid palette(highlight); }
QToolButton {
    background: palette(alternate-base); color: palette(text);
    padding: 5px 9px; border: 1px solid palette(midlight); border-radius: 5px;
}
QToolButton:hover, QToolButton:focus { border-color: palette(highlight); }
QTreeWidget::item { border-bottom: 1px solid palette(alternate-base); }
QTreeWidget::item:selected {
    background: palette(highlight); color: palette(highlighted-text);
}
QSplitter::handle { background: transparent; }
"""


def tool(action: QAction) -> QToolButton:
    """Bind a visible keyboard-accessible button to a menu action."""
    button = QToolButton()
    button.setDefaultAction(action)
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    return button


# Windows' own icon fonts: Segoe Fluent Icons on Windows 11, Segoe MDL2
# Assets on Windows 10. Both have the refresh arrow at the same code point.
ICON_FONTS = ("Segoe Fluent Icons", "Segoe MDL2 Assets")
REFRESH_GLYPH = "\ue72c"


def icon_tool(action: QAction, glyph: str) -> QToolButton:
    """Show an action as an icon button, named and described for everyone.

    - Screen readers read the action's name, and the tooltip gives the
      name and its shortcut.
    - The button follows the action's enabled state.
    """
    button = QToolButton()
    button.setText(glyph)
    font = QFont()
    font.setFamilies(list(ICON_FONTS))
    font.setPointSize(12)
    button.setFont(font)
    name = action.text().replace("&", "")
    shortcut = action.shortcut().toString(
        QKeySequence.SequenceFormat.NativeText
    )
    button.setToolTip(f"{name} ({shortcut})" if shortcut else name)
    button.setAccessibleName(name)
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    button.setEnabled(action.isEnabled())
    button.clicked.connect(action.trigger)
    action.enabledChanged.connect(button.setEnabled)
    return button


def _panel(name: str) -> tuple[QFrame, QVBoxLayout]:
    """Create a panel with a consistent inset and spacing."""
    panel = QFrame()
    panel.setObjectName(name)
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(14, 16, 14, 12)
    layout.setSpacing(9)
    return panel, layout


def _library_panel(navigation: QWidget, add: QAction) -> QFrame:
    """Give subscriptions and folders a persistent place in the sidebar."""
    rail, sidebar = _panel("rail")
    brand = QHBoxLayout()
    icon = QLabel()
    icon.setPixmap(QIcon(str(ASSETS_DIR / "plain_rss.ico")).pixmap(32, 32))
    brand.addWidget(icon)
    name = QLabel("PlainRSS")
    name.setObjectName("brand")
    brand.addWidget(name, 1)
    sidebar.addLayout(brand)
    sidebar.addSpacing(8)
    subscribe = QPushButton("+  Add feed")
    subscribe.setObjectName("subscribe")
    subscribe.clicked.connect(add.trigger)
    add.changed.connect(lambda: subscribe.setEnabled(add.isEnabled()))
    sidebar.addWidget(subscribe)
    sidebar.addWidget(navigation, 1)
    return rail


class ReadingWorkspace(QWidget):
    """Group library navigation, the article list and the selected reader."""

    def __init__(
        self,
        navigation: QWidget,
        articles: QWidget,
        preview: QWidget,
        library_actions: tuple[QAction, QAction, QAction],
        reader_actions: list[QAction],
    ) -> None:
        """Place reading tools beside the content they affect."""
        super().__init__()
        self._navigation = navigation
        self.apply_theme()
        application = QGuiApplication.instance()
        if isinstance(application, QGuiApplication):
            # The scheme changes before Windows' style swaps the palette, so
            # recolor on the next pass, when palette() gives the new colors.
            application.styleHints().colorSchemeChanged.connect(
                lambda _scheme: QTimer.singleShot(0, self.apply_theme)
            )
        add, refresh, import_opml = library_actions
        rail = _library_panel(navigation, add)
        middle = self._article_panel(articles, refresh, import_opml)
        right, reader = _panel("panel")
        reader_title = QLabel("Reader")
        reader_title.setObjectName("heading")
        reader.addWidget(reader_title)
        buttons = QHBoxLayout()
        for action in reader_actions:
            buttons.addWidget(tool(action))
        buttons.addStretch()
        reader.addLayout(buttons)
        reader.addWidget(preview, 1)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)
        for panel in (rail, middle, right):
            splitter.addWidget(panel)
        splitter.setSizes([210, 420, 510])
        splitter.setStretchFactor(2, 1)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 4)
        layout.addWidget(splitter)

    def apply_theme(self, dark: bool | None = None) -> None:  # noqa: FBT001
        """Color the sidebar for a theme, or for the current Windows theme."""
        colors = sidebar_colors(dark)
        self.setStyleSheet(_STYLE + sidebar_style(colors))
        set_colors = getattr(self._navigation, "set_colors", None)
        if callable(set_colors):
            set_colors(colors)

    def _article_panel(
        self, articles: QWidget, refresh: QAction, import_opml: QAction
    ) -> QWidget:
        """Place search and subscription import beside the article list."""
        middle, listing = _panel("panel")
        title_row = QHBoxLayout()
        self.title = QLabel("All articles")
        self.title.setObjectName("heading")
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setMinimumWidth(0)
        title_row.addWidget(self.title, 1)
        title_row.addWidget(icon_tool(refresh, REFRESH_GLYPH))
        listing.addLayout(title_row)
        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setAccessibleName("Search articles")
        self.search.setPlaceholderText("Search articles…")
        self.search.setClearButtonEnabled(True)
        listing.addWidget(self.search)
        self.count = QLabel()
        self.count.setObjectName("count")
        listing.addWidget(self.count)
        self.results = QStackedWidget()
        self.results.addWidget(articles)
        empty = QWidget()
        message = QVBoxLayout(empty)
        message.addStretch()
        self.empty_title = QLabel()
        self.empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_title.setWordWrap(True)
        message.addWidget(self.empty_title)
        self.import_button = tool(import_opml)
        message.addWidget(
            self.import_button, alignment=Qt.AlignmentFlag.AlignCenter
        )
        message.addStretch()
        self.results.addWidget(empty)
        listing.addWidget(self.results, 1)
        return middle

    def show_results(self, count: int, *, subscribed: bool) -> None:
        """Show an actionable empty library or an empty filter result."""
        self.count.setText(
            f"{count} article" if count == 1 else f"{count} articles"
        )
        self.results.setCurrentIndex(0 if count else 1)
        self.empty_title.setText(
            "No matching articles"
            if subscribed
            else "Add your first feed or import subscriptions."
        )
        self.import_button.setVisible(not subscribed)
