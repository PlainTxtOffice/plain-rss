"""Display collections, folders, subscriptions and their unread counts."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import QListWidget, QListWidgetItem

if TYPE_CHECKING:
    from plain_rss.domains.library.reader import Feed


class SubscriptionListPane(QListWidget):
    """Navigate reading collections and individual subscriptions."""

    def __init__(self) -> None:
        """Create the library navigation list."""
        super().__init__()
        self.setAccessibleName("Library navigation")
        self.setObjectName("navigation")
        self.setWordWrap(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def _section(self, title: str) -> None:
        """Insert a noninteractive section label."""
        row = QListWidgetItem(title.upper())
        row.setFlags(Qt.ItemFlag.NoItemFlags)
        font = row.font()
        font.setPointSize(8)
        font.setBold(True)
        row.setFont(font)
        self.addItem(row)

    def render_scopes(
        self, feeds: list[Feed], folders: list[str], scope: str
    ) -> None:
        """Rebuild navigation while retaining the user's current scope."""
        with QSignalBlocker(self):
            self.clear()
            self._section("Library")
            self._row("All articles", "all", scope)
            self._row("Unread", "unread", scope, sum(f.unread for f in feeds))
            self._row("Starred", "starred", scope)
            self._section("Folders")
            self._row("Unfiled", "unfiled", scope)
            for folder in folders:
                self._row(folder, f"folder:{folder}", scope)
            self._section("Subscriptions")
            for feed in feeds:
                self._row(feed.title, feed.url, scope, feed.unread)
            if self.currentItem() is None:
                self.setCurrentRow(1)

    def _row(self, label: str, key: str, scope: str, count: int = 0) -> None:
        """Add a selectable row with a stable scope identifier."""
        row = QListWidgetItem(f"{label}    {count}" if count else label)
        row.setData(Qt.ItemDataRole.UserRole, key)
        row.setData(Qt.ItemDataRole.UserRole + 1, label)
        row.setToolTip(label)
        self.addItem(row)
        if key == scope:
            self.setCurrentItem(row)

    def scope(self) -> str:
        """Return the selected scope key."""
        row = self.currentItem()
        return row.data(Qt.ItemDataRole.UserRole) if row else "all"

    def label(self) -> str:
        """Return the selection's title without its unread count."""
        row = self.currentItem()
        return row.data(Qt.ItemDataRole.UserRole + 1) if row else "All articles"
