"""Coordinate one feed download batch and its transactional library updates."""

from __future__ import annotations

import sqlite3
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, Signal

from plain_rss.gui.events.feed_loader import FeedRefresh

if TYPE_CHECKING:
    from plain_rss.domains.feeds.rss import (
        FeedFetcher,
        ParsedFeed,
        Subscription,
    )
    from plain_rss.domains.library.reader import Library


class SubscriptionRefresh(QObject):
    """Serialize manual refreshes, imports and new subscription discovery."""

    started = Signal()
    updated = Signal(str)
    finished = Signal()

    def __init__(
        self, library: Library, fetcher: FeedFetcher, parent: QObject
    ) -> None:
        """Commit results on the GUI thread and track failed downloads."""
        super().__init__(parent)
        self.library = library
        self.fetcher = fetcher
        self.thread_task: FeedRefresh | None = None
        self.adding = False
        self.retention = 200
        self.failures: list[str] = []
        self.loaded = 0

    def start(
        self, feeds: tuple[Subscription, ...], *, adding: bool = False
    ) -> None:
        """Start one batch and notify the workspace of its outcome."""
        if not feeds or self.thread_task is not None:
            return
        self.adding = adding
        self.failures.clear()
        self.loaded = 0
        task = FeedRefresh(feeds, self.fetcher, discover=adding)
        task.feed_loaded.connect(self._merge)
        task.feed_failed.connect(self._failed)
        task.finished.connect(self._finish)
        self.thread_task = task
        self.started.emit()
        task.start()

    def _merge(self, url: str, parsed: ParsedFeed) -> None:
        """Use the discovered address as the identity of a new subscription."""
        if self.adding:
            url = parsed.address or url
            if any(f.url == url for f in self.library.feeds()):
                self._failed(url, "That feed is already subscribed.")
                return
        try:
            self.library.merge(url, parsed, self.retention, adding=self.adding)
        except sqlite3.Error as error:
            self._failed(url, str(error))
            return
        self.loaded += 1
        self.updated.emit(url)

    def _failed(self, url: str, reason: str) -> None:
        """Retain user-facing failures until the batch completes."""
        self.failures.append(f"{url} — {reason}")

    def _finish(self) -> None:
        """Release the completed thread before notifying the workspace."""
        task = self.thread_task
        self.thread_task = None
        if task:
            task.deleteLater()
        self.finished.emit()

    def interrupt(self) -> bool:
        """Request shutdown and return whether the caller needs to wait."""
        if self.thread_task is None:
            return False
        self.thread_task.requestInterruption()
        return True
