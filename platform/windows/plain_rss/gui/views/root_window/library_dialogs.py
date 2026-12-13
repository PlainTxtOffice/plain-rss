"""Desktop prompts for organizing and exchanging subscriptions."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import ParseError
from PySide6.QtCore import QIODevice, QSaveFile
from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

from plain_rss.domains.feeds.opml import (
    ImportResult,
    Outline,
    read_opml,
    write_opml,
)
from plain_rss.domains.library.sections import (
    export_name,
    no_folder_name,
    section,
)

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget

    from plain_rss.domains.library.reader import Feed, Library


def confirm(parent: QWidget, title: str, detail: str) -> bool:
    """Require an affirmative choice before applying a destructive change."""
    return (
        QMessageBox.question(
            parent, title, detail, defaultButton=QMessageBox.StandardButton.No
        )
        == QMessageBox.StandardButton.Yes
    )


class LibraryDialogs:
    """Run user-initiated folder, feed and subscription file operations."""

    def __init__(self, parent: QWidget, library: Library) -> None:
        """Bind the dialogs to the open library."""
        self.parent = parent
        self.library = library

    def folder(self, previous: str = "") -> str:
        """Prompt for a new or renamed folder."""
        name, ok = QInputDialog.getText(
            self.parent,
            "Rename folder" if previous else "New folder",
            "Folder name",
            text=previous,
        )
        if ok:
            try:
                return self.library.save_folder(name, previous)
            except ValueError as error:
                QMessageBox.warning(self.parent, "Folder name", str(error))
        return previous

    def move(self, feed: Feed) -> None:
        """Move a subscription into a chosen folder."""
        folders = self.library.folders()
        # Podcasts or YouTube takes the place of Unfiled for such a feed.
        outside = no_folder_name(feed, folders)
        choices = [*([outside] if outside else []), *folders]
        if not choices:
            return
        current = section(feed, folders).removeprefix("folder:")
        target, ok = QInputDialog.getItem(
            self.parent,
            "Move feed",
            "Folder",
            choices,
            choices.index(current) if current in choices else 0,
            editable=False,
        )
        if ok:
            self.library.move_feed(
                feed.url, target if target in folders else ""
            )

    def rename(self, feed: Feed) -> None:
        """Save a nonblank custom subscription title."""
        title, ok = QInputDialog.getText(
            self.parent, "Rename feed", "Feed name", text=feed.title
        )
        if ok and title.strip():
            self.library.rename_feed(feed.url, title)

    def read_import(self) -> ImportResult | None:
        """Read and commit valid OPML feeds before their initial refresh."""
        path, _filter = QFileDialog.getOpenFileName(
            self.parent,
            "Import subscriptions",
            "",
            "OPML (*.opml *.xml);;All files (*)",
        )
        if not path:
            return None
        try:
            result = read_opml(
                Path(path).read_bytes(), {f.url for f in self.library.feeds()}
            )
            self.library.import_feeds(result.feeds)
        except (OSError, ValueError, ParseError, DefusedXmlException) as error:
            QMessageBox.warning(self.parent, "Import OPML", str(error))
            return None
        return result

    def export_opml(self) -> None:
        """Atomically export the current subscription outlines."""
        path, _filter = QFileDialog.getSaveFileName(
            self.parent,
            "Export subscriptions",
            "PlainRSS Subscriptions.opml",
            "OPML (*.opml)",
        )
        if path:
            folders = self.library.folders()
            payload = write_opml(
                [
                    Outline(f.title, f.url, export_name(f, folders))
                    for f in self.library.feeds()
                ]
            )
            target = QSaveFile(path)
            if (
                not target.open(QIODevice.OpenModeFlag.WriteOnly)
                or target.write(payload) != len(payload)
                or not target.commit()
            ):
                QMessageBox.warning(
                    self.parent, "Export OPML", target.errorString()
                )
