"""List the app's keyboard shortcuts, read from its own menus.

The list is built from the menu commands each time it opens, so it always
matches what the keys really do.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

if TYPE_CHECKING:
    from PySide6.QtWidgets import QMainWindow, QMenu, QWidget

# Keys handled outside the menus: (place, command, keys).
PANE_KEYS = (
    ("Window", "Close PlainRSS", "Alt+F4"),
    ("Sidebar", "Collapse a folder, or go to a feed's folder", "Left"),
    ("Sidebar", "Expand a folder", "Right"),
)


def _plain(text: str) -> str:
    """Return a menu label without its access-key marker or ellipsis."""
    return text.replace("&", "").removesuffix("…").removesuffix("...")


def shortcut_rows(window: QMainWindow) -> list[tuple[str, str, str]]:
    """Return (menu, command, keys) for every menu command with a shortcut.

    - Commands keep their menu order, then the pane keys follow.
    - A command with more than one shortcut lists them all.
    """
    rows: list[tuple[str, str, str]] = []
    for menu_action in window.menuBar().actions():
        menu: QMenu | None = menu_action.menu()  # type: ignore[assignment]
        if menu is None:
            continue
        for action in menu.actions():
            keys = [
                sequence.toString(QKeySequence.SequenceFormat.NativeText)
                for sequence in action.shortcuts()
                if not sequence.isEmpty()
            ]
            if keys:
                rows.append(
                    (
                        _plain(menu_action.text()),
                        _plain(action.text()),
                        " or ".join(keys),
                    )
                )
    rows.extend(PANE_KEYS)
    return rows


class ShortcutsDialog(QDialog):
    """Show every keyboard shortcut in a read-only table."""

    def __init__(
        self, rows: list[tuple[str, str, str]], parent: QWidget | None
    ) -> None:
        """Fill the table with ``rows`` of place, command, and keys."""
        super().__init__(parent)
        self.setWindowTitle("Keyboard Shortcuts")
        self.setMinimumSize(520, 420)
        layout = QVBoxLayout(self)
        self.table = QTableWidget(len(rows), 3, self)
        self.table.setObjectName("shortcutsTable")
        self.table.setHorizontalHeaderLabels(["Menu", "Command", "Shortcut"])
        self.table.setAccessibleName("Keyboard shortcuts")
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        for row, values in enumerate(rows):
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(value))
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.table)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


def show_shortcuts_dialog(window: QMainWindow) -> None:
    """Open the Keyboard Shortcuts window for ``window``'s menus."""
    ShortcutsDialog(shortcut_rows(window), window).exec()
