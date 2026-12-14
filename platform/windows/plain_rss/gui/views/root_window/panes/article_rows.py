"""Draw article titles and publisher names in the desktop article list."""

from __future__ import annotations

from typing import override

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QRect, QSize, Qt
from PySide6.QtGui import QFont, QFontMetrics, QPainter, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)

from plain_rss.domains.feeds.rss import FeedEntry


class ArticleTitleDelegate(QStyledItemDelegate):
    """Render source and read state with system fonts and selection colors."""

    @override
    def sizeHint(
        self,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> QSize:
        """Allow space for two lines at the system font size."""
        size = super().sizeHint(option, index)
        size.setHeight(option.fontMetrics.lineSpacing() * 2 + 14)
        return size

    @override
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        """Use native selection rendering and elide long publisher titles."""
        entry = index.data(Qt.ItemDataRole.UserRole)
        if not isinstance(entry, FeedEntry):
            super().paint(painter, option, index)
            return
        styled = QStyleOptionViewItem(option)
        self.initStyleOption(styled, index)
        # The row is highlighted already; skip the frame around one cell.
        styled.state &= ~QStyle.StateFlag.State_HasFocus
        title = styled.text
        styled.text = ""
        style = styled.widget.style() if styled.widget else QApplication.style()
        style.drawControl(
            QStyle.ControlElement.CE_ItemViewItem,
            styled,
            painter,
            styled.widget,
        )
        selected = bool(styled.state & QStyle.StateFlag.State_Selected)
        role = (
            QPalette.ColorRole.HighlightedText
            if selected
            else QPalette.ColorRole.Text
        )
        painter.save()
        painter.setPen(styled.palette.color(role))
        rect = styled.rect.adjusted(8, 4, -6, -4)
        font = QFont(option.font)
        font.setBold(not entry.is_read)
        metrics = QFontMetrics(font)
        line = QRect(rect.x(), rect.y(), rect.width(), metrics.height())
        painter.setFont(font)
        painter.drawText(
            line,
            Qt.AlignmentFlag.AlignVCenter,
            metrics.elidedText(
                title, Qt.TextElideMode.ElideRight, rect.width()
            ),
        )
        font.setBold(False)
        font.setPointSizeF(max(8, option.font.pointSizeF() - 1))
        painter.setFont(font)
        painter.setOpacity(0.82)
        metrics = QFontMetrics(font)
        line.moveTop(line.bottom() + 2)
        painter.drawText(
            line,
            Qt.AlignmentFlag.AlignVCenter,
            metrics.elidedText(
                entry.feed_title, Qt.TextElideMode.ElideRight, rect.width()
            ),
        )
        painter.restore()
