"""Display collections, folders, subscriptions and their unread counts."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import (
    QMimeData,
    QModelIndex,
    QPersistentModelIndex,
    QPointF,
    QSignalBlocker,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QDrag,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QFontMetrics,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QListWidget,
    QListWidgetItem,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)

from plain_rss.domains.library.sections import (
    BUILT_IN,
    PODCASTS,
    UNFILED,
    YOUTUBE,
    drop_folder,
    section,
)
from plain_rss.gui.views.root_window.theme import (
    SidebarColors,
    sidebar_colors,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

    from plain_rss.domains.library.reader import Feed

KEY = Qt.ItemDataRole.UserRole
LABEL = Qt.ItemDataRole.UserRole + 1
COUNT = Qt.ItemDataRole.UserRole + 2
KIND = Qt.ItemDataRole.UserRole + 3
DEPTH = Qt.ItemDataRole.UserRole + 4
# "open" or "closed" on a folder row; empty on every other row.
STATE = Qt.ItemDataRole.UserRole + 5
# The mark drawn before a folder row's label: "folder" for the user's own
# folders, or the built-in group's own outline icon.
ICON = Qt.ItemDataRole.UserRole + 6
# Carries a dragged subscription's address within the sidebar.
FEED_MIME = "application/x-plainrss-feed"

# Built-in groups get outline icons, so they read as part of the app rather
# than folders the user made.
GROUP_ICONS = {UNFILED: "inbox", PODCASTS: "podcast", YOUTUBE: "video"}

INDENT = 16
MARK_WIDTH = 20
ARROW_WIDTH = 14
# The stylesheet pads and borders each row by about this much on each side.
EDGE = 11
COUNT_GAP = 8

type Row = tuple[str, str, str, int, int, str]
type Index = QModelIndex | QPersistentModelIndex


def folder_icon(key: str) -> str:
    """Return the icon name for a folder row's scope key."""
    return GROUP_ICONS.get(key, "folder")


def _draw_group_icon(
    painter: QPainter, name: str, left: int, middle: int
) -> None:
    """Draw a built-in group's outline icon in a 14 by 12 box.

    - The painter's pen and brush color are set by the caller.
    """
    pen = painter.pen()
    color = pen.color()
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if name == "inbox":
        painter.drawRoundedRect(left, middle - 5, 14, 10, 2, 2)
        painter.drawPolyline(
            [
                QPointF(left + across, middle + down)
                for across, down in (
                    (0, 1),
                    (4, 1),
                    (5, 3),
                    (9, 3),
                    (10, 1),
                    (14, 1),
                )
            ]
        )
    elif name == "podcast":
        painter.drawRoundedRect(left + 4, middle - 6, 6, 8, 3, 3)
        painter.drawArc(left + 1, middle - 6, 12, 10, 180 * 16, 180 * 16)
        painter.drawLine(
            QPointF(left + 7, middle + 4), QPointF(left + 7, middle + 6)
        )
    elif name == "video":
        painter.drawRoundedRect(left, middle - 5, 14, 10, 3, 3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawPolygon(
            [
                QPointF(left + 5.5, middle - 2.5),
                QPointF(left + 5.5, middle + 2.5),
                QPointF(left + 9.5, middle),
            ]
        )


def _lead(kind: str) -> int:
    """Return the width a row's marks take before its label."""
    if kind == "folder":
        return ARROW_WIDTH + MARK_WIDTH
    return MARK_WIDTH if kind == "feed" else 0


class _RowDelegate(QStyledItemDelegate):
    """Draw each row's marks, indentation and right-aligned unread count."""

    def initStyleOption(  # noqa: N802 - Qt override
        self, option: QStyleOptionViewItem, index: Index
    ) -> None:
        """Indent nested rows and leave room for the marks and the count."""
        super().initStyleOption(option, index)
        kind = index.data(KIND)
        if kind == "section":
            return
        option.rect.adjust(INDENT * (index.data(DEPTH) or 0), 0, 0, 0)  # type: ignore[attr-defined]
        if kind == "folder":
            option.font.setBold(True)  # type: ignore[attr-defined]
        # Measure with the row's own font: a bold folder name is wider.
        metrics = QFontMetrics(option.font)  # type: ignore[attr-defined]
        count = index.data(COUNT) or 0
        reserved = _lead(kind)
        if count:
            reserved += metrics.horizontalAdvance(str(count)) + COUNT_GAP
        room = option.rect.width() - 2 * EDGE - reserved  # type: ignore[attr-defined]
        space = max(metrics.horizontalAdvance(" "), 1)
        option.text = " " * -(-_lead(kind) // space) + metrics.elidedText(  # type: ignore[attr-defined]
            index.data(LABEL) or "", Qt.TextElideMode.ElideRight, max(room, 20)
        )

    def _colors(self) -> SidebarColors:
        """Return the colors of the list this delegate draws for."""
        pane = self.parent()
        if isinstance(pane, SubscriptionListPane):
            return pane.colors
        return sidebar_colors()

    def paint(
        self, painter: QPainter, option: QStyleOptionViewItem, index: Index
    ) -> None:
        """Paint the styled row, then its marks and unread count over it."""
        pane = self.parent()
        if (
            isinstance(pane, SubscriptionListPane)
            and index.data(KIND) == "folder"
            and index.data(KEY) == pane.drop_target
        ):
            painter.fillRect(
                option.rect,  # type: ignore[attr-defined]
                QColor(pane.colors.hover_background),
            )
        super().paint(painter, option, index)
        kind = index.data(KIND)
        if kind == "section":
            return
        rect = option.rect.adjusted(  # type: ignore[attr-defined]
            INDENT * (index.data(DEPTH) or 0) + EDGE, 0, -EDGE, 0
        )
        selected = bool(option.state & QStyle.StateFlag.State_Selected)  # type: ignore[attr-defined]
        count = index.data(COUNT) or 0
        colors = self._colors()
        muted, accent = QColor(colors.muted), QColor(colors.accent)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, middle = rect.left(), rect.center().y()
        if kind == "folder":
            pen = QPen(muted, 1.6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            if index.data(STATE) == "closed":
                points = [(2, -4), (6, 0), (2, 4)]
            else:
                points = [(0, -2), (4, 2), (8, -2)]
            painter.drawPolyline(
                [QPointF(left + x, middle + y) for x, y in points]
            )
            icon = left + ARROW_WIDTH
            name = index.data(ICON) or "folder"
            color = {
                "video": QColor(colors.youtube_icon),
                "podcast": QColor(colors.podcast_icon),
            }.get(name, accent if selected else muted)
            if name == "folder":
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                painter.drawRoundedRect(icon, middle - 6, 6, 3, 1, 1)
                painter.drawRoundedRect(icon, middle - 4, 14, 10, 2, 2)
            else:
                pen.setColor(color)
                painter.setPen(pen)
                _draw_group_icon(painter, name, icon, middle)
        elif kind == "feed":
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(accent if count else QColor(colors.quiet_dot))
            painter.drawEllipse(left + 4, middle - 3, 6, 6)
        if count:
            painter.setPen(QColor(colors.selected_text) if selected else muted)
            painter.drawText(
                rect,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                str(count),
            )
        painter.restore()


class SubscriptionListPane(QListWidget):
    """Navigate reading collections, folders and their subscriptions."""

    # Emitted with the collapsed folders' scope keys when the user folds or
    # unfolds one, so the window can remember them.
    collapsed_changed = Signal(tuple)
    # Emitted with a subscription's address and the folder to file it in
    # ("" for none) when the user drags it onto a folder or group.
    feed_dropped = Signal(str, str)

    def __init__(self) -> None:
        """Create the library navigation list."""
        super().__init__()
        self.setAccessibleName("Library navigation")
        self.setObjectName("navigation")
        self.setWordWrap(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.colors = sidebar_colors()
        self.setItemDelegate(_RowDelegate(self))
        self._collapsed: set[str] = set()
        self._feeds: list[Feed] = []
        self._folders: list[str] = []
        self._show_empty = True
        # The folder row a dragged subscription would be filed in.
        self.drop_target = ""
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)

    def set_colors(self, colors: SidebarColors) -> None:
        """Draw the rows' marks and counts in a theme's colors."""
        self.colors = colors
        self.viewport().update()

    def set_show_empty(self, show: bool) -> None:  # noqa: FBT001
        """Choose whether folders and groups without feeds are listed."""
        self._show_empty = show

    def set_collapsed(self, keys: Iterable[str]) -> None:
        """Restore which folders were collapsed, before the first render."""
        self._collapsed = set(keys)

    def collapsed(self) -> tuple[str, ...]:
        """Return the scope keys of the collapsed folders that still exist."""
        valid = {f"folder:{name}" for name in self._folders} | set(BUILT_IN)
        return tuple(sorted(self._collapsed & valid))

    def _groups(self) -> list[tuple[str, str, list[Feed]]]:
        """Return each listed folder's scope key, label and subscriptions.

        - Unfiled, Podcasts and YouTube come first, as on iOS and
          Android, then the user's folders.
        - A folder or group without feeds is left out when the Show empty
          folders setting is off.
        """
        labels = BUILT_IN | {f"folder:{name}": name for name in self._folders}
        members: dict[str, list[Feed]] = {key: [] for key in labels}
        for feed in self._feeds:
            members[section(feed, self._folders)].append(feed)
        return [
            (key, label, members[key])
            for key, label in labels.items()
            if self._show_empty or members[key]
        ]

    def _rows(self) -> list[Row]:
        """List every row as kind, key, label, unread count, depth and state.

        - Each folder is followed by its subscriptions, so a subscription is
          always shown where it is filed. A collapsed folder hides them and
          keeps its unread total.
        - When empty folders are hidden and every subscription is Unfiled,
          there is nothing to file under, so subscriptions are listed on
          their own.
        """
        feeds = self._feeds
        rows: list[Row] = [
            ("section", "", "Library", 0, 0, ""),
            ("scope", "all", "All articles", 0, 0, ""),
            ("scope", "unread", "Unread", sum(f.unread for f in feeds), 0, ""),
            ("scope", "starred", "Starred", 0, 0, ""),
        ]
        groups = self._groups()
        if not self._folders and all(key == UNFILED for key, *_ in groups):
            rows.append(("section", "", "Subscriptions", 0, 0, ""))
            rows.extend(
                ("feed", f.url, f.title, f.unread, 0, "") for f in feeds
            )
            return rows
        rows.append(("section", "", "Folders", 0, 0, ""))
        for key, label, members in groups:
            unread = sum(f.unread for f in members)
            closed = key in self._collapsed
            state = "closed" if closed else "open"
            rows.append(("folder", key, label, unread, 0, state))
            if not closed:
                rows.extend(
                    ("feed", f.url, f.title, f.unread, 1, "") for f in members
                )
        return rows

    def _folder_of(self, scope: str) -> str:
        """Return the key of the folder a subscription is listed under."""
        groups = self._groups()
        if not self._folders and all(key == UNFILED for key, *_ in groups):
            return ""
        for key, _, members in groups:
            if any(feed.url == scope for feed in members):
                return key
        return ""

    def render_scopes(
        self, feeds: list[Feed], folders: list[str], scope: str
    ) -> None:
        """Show the library's rows while keeping the selection and position.

        - Rows are updated in place when the same rows are still present, so
          choosing a row never rebuilds the list under the pointer or moves
          the scroll position.
        - A collapsed folder is opened when the scope to show is one of its
          subscriptions, such as a feed that was just added to it.
        """
        self._feeds, self._folders = feeds, folders
        holder = self._folder_of(scope)
        if holder in self._collapsed:
            self._collapsed.discard(holder)
            self.collapsed_changed.emit(self.collapsed())
        self._show(scope)

    def _show(self, scope: str) -> None:
        """Bring the list in line with the stored library and fold state."""
        rows = self._rows()
        present = [
            (self.item(i).data(KIND), self.item(i).data(KEY))
            for i in range(self.count())
        ]
        with QSignalBlocker(self):
            if present == [(kind, key) for kind, key, *_ in rows]:
                for i, row in enumerate(rows):
                    self._fill(self.item(i), row)
            else:
                position = self.verticalScrollBar().value()
                self.clear()
                for row in rows:
                    item = QListWidgetItem()
                    self._fill(item, row)
                    self.addItem(item)
                self.verticalScrollBar().setValue(position)
            self._select(scope)

    def _fill(self, item: QListWidgetItem, row: Row) -> None:
        """Set a row's text, tooltip and the data the delegate draws from."""
        kind, key, label, count, depth, state = row
        if kind == "section":
            item.setText(label.upper())
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            font = item.font()
            font.setPointSize(8)
            font.setBold(True)
            item.setFont(font)
        else:
            # Screen readers get the details as text; the delegate draws them.
            text = label
            if state == "closed":
                text += ", collapsed"
            if count:
                text += f", {count} unread"
            item.setText(text)
            item.setToolTip(label)
            flags = item.flags() & ~Qt.ItemFlag.ItemIsDropEnabled
            if kind == "feed":
                flags |= Qt.ItemFlag.ItemIsDragEnabled
            else:
                flags &= ~Qt.ItemFlag.ItemIsDragEnabled
            if item.flags() != flags:
                item.setFlags(flags)
        for role, value in (
            (KEY, key),
            (LABEL, label),
            (COUNT, count),
            (KIND, kind),
            (DEPTH, depth),
            (STATE, state),
            (ICON, folder_icon(key) if kind == "folder" else ""),
        ):
            if item.data(role) != value:
                item.setData(role, value)

    def _select(self, scope: str) -> None:
        """Make the row for a scope current, or All articles when it is gone."""
        current = self.currentItem()
        if current is not None and current.data(KEY) == scope:
            if not current.isSelected():
                current.setSelected(True)
            return
        fallback = None
        for i in range(self.count()):
            item = self.item(i)
            if item.data(KIND) == "section":
                continue
            if item.data(KEY) == scope:
                self.setCurrentItem(item)
                return
            if item.data(KEY) == "all":
                fallback = item
        if fallback is not None:
            self.setCurrentItem(fallback)

    def set_folder_collapsed(self, key: str, collapsed: bool) -> None:  # noqa: FBT001
        """Fold or unfold one folder, keeping the reader's place.

        - A selected subscription that the fold hides hands the selection to
          its folder, so the article list never shows a hidden row's articles.
        """
        if collapsed == (key in self._collapsed):
            return
        scope = self.scope()
        if collapsed:
            self._collapsed.add(key)
            if self._folder_of(scope) == key:
                scope = key
        else:
            self._collapsed.discard(key)
        moved = scope != self.scope()
        self._show(scope)
        self.collapsed_changed.emit(self.collapsed())
        if moved:
            self.currentItemChanged.emit(self.currentItem(), None)

    def target_of(self, item: QListWidgetItem | None) -> str:
        """Return the folder or group a drop on ``item`` files into."""
        if item is None:
            return ""
        if item.data(KIND) == "folder":
            return item.data(KEY)
        if item.data(KIND) == "feed":
            return self._folder_of(item.data(KEY))
        return ""

    def drop_destination(self, url: str, target: str) -> str | None:
        """Return the folder ``url`` would move to, or None if it cannot."""
        feed = next((f for f in self._feeds if f.url == url), None)
        if feed is None or not target:
            return None
        return drop_folder(feed, target, self._folders)

    def startDrag(self, supportedActions: Qt.DropAction) -> None:  # noqa: N802, N803 - Qt override
        """Drag the selected subscription without removing its row."""
        del supportedActions
        item = self.currentItem()
        if item is None or item.data(KIND) != "feed":
            return
        data = QMimeData()
        data.setData(FEED_MIME, item.data(KEY).encode())
        drag = QDrag(self)
        drag.setMimeData(data)
        drag.exec(Qt.DropAction.MoveAction)
        self._set_drop_target("")

    def _set_drop_target(self, key: str) -> None:
        if key != self.drop_target:
            self.drop_target = key
            self.viewport().update()

    def _drop_for(
        self, event: QDragMoveEvent | QDropEvent
    ) -> tuple[str, str] | None:
        """Return the dragged address and its new folder, if it can drop."""
        if not event.mimeData().hasFormat(FEED_MIME):
            return None
        url = bytes(event.mimeData().data(FEED_MIME).data()).decode()
        target = self.target_of(self.itemAt(event.position().toPoint()))
        folder = self.drop_destination(url, target)
        if folder is None:
            return None
        self._set_drop_target(target)
        return url, folder

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802 - Qt override
        """Accept only subscriptions dragged within the sidebar."""
        if event.mimeData().hasFormat(FEED_MIME):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:  # noqa: N802 - Qt override
        """Highlight the folder under the pointer when the feed can go there."""
        if self._drop_for(event):
            event.acceptProposedAction()
        else:
            self._set_drop_target("")
            event.ignore()

    def dragLeaveEvent(self, event) -> None:  # noqa: ANN001, N802 - Qt override
        """Clear the highlight when the drag leaves the sidebar."""
        self._set_drop_target("")
        event.accept()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802 - Qt override
        """File the dropped subscription in the folder under the pointer."""
        drop = self._drop_for(event)
        self._set_drop_target("")
        if drop is None:
            event.ignore()
            return
        event.acceptProposedAction()
        self.feed_dropped.emit(*drop)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt override
        """Fold or unfold a folder when its arrow is pressed.

        - The rest of the row selects the folder as before.
        """
        item = self.itemAt(event.position().toPoint())
        if (
            item is not None
            and item.data(KIND) == "folder"
            and event.button() == Qt.MouseButton.LeftButton
        ):
            arrow_end = self.visualItemRect(item).left() + EDGE + ARROW_WIDTH
            if event.position().x() <= arrow_end + 2:
                self.set_folder_collapsed(
                    item.data(KEY), item.data(STATE) == "open"
                )
                event.accept()
                return
        super().mousePressEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt override
        """Fold with Left and unfold with Right, as in a file tree.

        - Left on a subscription moves to its folder.
        """
        item = self.currentItem()
        key = event.key()
        if item is not None and key in {Qt.Key.Key_Left, Qt.Key.Key_Right}:
            if item.data(KIND) == "folder":
                self.set_folder_collapsed(
                    item.data(KEY), key == Qt.Key.Key_Left
                )
                return
            holder = self._folder_of(item.data(KEY))
            if holder and key == Qt.Key.Key_Left:
                for i in range(self.count()):
                    if self.item(i).data(KEY) == holder:
                        self.setCurrentItem(self.item(i))
                        break
                return
        super().keyPressEvent(event)

    def scope(self) -> str:
        """Return the selected scope key."""
        row = self.currentItem()
        return row.data(KEY) if row else "all"

    def label(self) -> str:
        """Return the selection's title without its unread count."""
        row = self.currentItem()
        return row.data(LABEL) if row else "All articles"
