"""Assemble a resizable desktop reading workspace with native palette colors."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon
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

_STYLE = """
QFrame#rail { background: #2b2d31; border-radius: 10px; }
QLabel#brand { color: #f4f1ea; font-size: 20px; font-weight: 650; }
QListWidget#navigation {
    background: transparent;
    border: 0;
    color: #f4f1ea;
    outline: 0;
}
QListWidget#navigation::item {
    padding: 6px 9px;
    border: 2px solid transparent;
    border-radius: 5px;
}
QListWidget#navigation::item:disabled { color: #bdb9b2; padding-top: 14px; }
QListWidget#navigation::item:selected {
    color: #fff;
    background: #474548;
    border-left-color: #f08a3c;
}
QListWidget#navigation::item:hover:!selected { background: #383a3e; }
QListWidget#navigation::item:focus { border: 2px solid #f5ac73; }
QPushButton#subscribe {
    color: #242427;
    background: #f39a55;
    border: 0;
    border-radius: 6px;
    padding: 8px;
    font-weight: bold;
}
QPushButton#subscribe:hover { background: #ffb278; }
QPushButton#subscribe:focus { border: 2px solid white; }
QFrame#panel {
    background: palette(base);
    border: 1px solid palette(midlight);
    border-radius: 10px;
}
QLabel#heading { font-weight: 650; font-size: 20px; }
QLabel#count { color: palette(text); }
QTreeWidget, QTextBrowser { background: palette(base); border: 0; }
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
QToolButton:disabled { color: palette(mid); }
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
    name = QLabel("Plain RSS")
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
        self.setStyleSheet(_STYLE)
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
        title_row.addWidget(tool(refresh))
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
