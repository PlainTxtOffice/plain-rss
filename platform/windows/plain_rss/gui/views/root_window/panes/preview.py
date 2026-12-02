"""Present private article text and explicitly permitted reader images."""

from __future__ import annotations

from dataclasses import replace
from html import escape
from typing import TYPE_CHECKING, override

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QImage, QTextDocument
from PySide6.QtWidgets import QMessageBox, QTextBrowser

from plain_rss.domains.feeds.addresses import is_video, web_address
from plain_rss.gui.events.reader_images import ReaderImages
from plain_rss.gui.views.root_window.dates import format_published

if TYPE_CHECKING:
    from plain_rss.config.settings import DateDisplayFormat
    from plain_rss.domains.feeds.rss import FeedEntry


class _PrivateDocument(QTextDocument):
    """Deny implicit filesystem and network loads from publisher content."""

    @override
    def loadResource(self, _kind: int, _url: QUrl | str) -> object:
        """Serve only raster images explicitly added to this document."""
        return None


class ArticlePreviewPane(QTextBrowser):
    """Render the selected article with article-scoped image permission."""

    def __init__(self, date_display_format: DateDisplayFormat) -> None:
        """Create an offline-by-default desktop reader."""
        super().__init__()
        self._date_display_format = date_display_format
        self._entry: FeedEntry | None = None
        self._images = ReaderImages(self)
        self._images.ready.connect(self._image_ready)
        self._allowed = False
        self.setAccessibleName("Article reader")
        self.setOpenLinks(False)
        self.anchorClicked.connect(self._open_link)
        self.clear_preview()

    def _open_link(self, url: QUrl) -> None:
        """Open only validated web links outside the reader."""
        if web_address(url.toString()):
            QDesktopServices.openUrl(url)

    def display_entry(self, entry: FeedEntry) -> None:
        """Render article changes, revoking permission when identity changes."""
        if (
            self._entry
            and replace(
                self._entry, is_read=entry.is_read, starred=entry.starred
            )
            == entry
        ):
            self._entry = entry
            return
        self._entry = entry
        self._allowed = False
        self._render()

    def _render(self) -> None:
        """Replace the document so revoked image resources leave memory."""
        self._images.clear()
        document = _PrivateDocument(self)
        document.setDocumentMargin(24)
        font = self.font()
        font.setPointSizeF(max(font.pointSizeF(), 11))
        document.setDefaultFont(font)
        document.setDefaultStyleSheet(
            "h1 {font-size:24pt;} p {margin:10px 0;} body {font-size:11pt;}"
        )
        previous = self.document()
        self.setDocument(document)
        if isinstance(previous, _PrivateDocument):
            previous.deleteLater()
        entry = self._entry
        if not entry:
            self.setPlaceholderText("Select an article to read it here.")
            return
        date = escape(
            format_published(entry.published, self._date_display_format)
        )
        label = (
            "Watch video" if is_video(entry.link) else "Open original article"
        )
        link = (
            f'<p><a href="{escape(entry.link)}">{label}</a></p>'
            if web_address(entry.link)
            else ""
        )
        images = (
            "".join(
                f'<p><img src="reader-image:{i}"></p>'
                for i in range(len(entry.images))
            )
            if self._allowed
            else ""
        )
        self.setHtml(
            f"<p>{escape(entry.feed_title)} &nbsp; · &nbsp; {date}</p>"
            f"<h1>{escape(entry.title)}</h1>{link}{images}{entry.summary}"
        )
        if self._allowed:
            for i, address in enumerate(entry.images):
                self._images.fetch(address, f"reader-image:{i}")

    def _image_ready(self, resource: str, image: QImage) -> None:
        """Expose decoded pixels only to the current reader document."""
        self.document().addResource(
            QTextDocument.ResourceType.ImageResource, QUrl(resource), image
        )
        self.document().markContentsDirty(0, self.document().characterCount())

    def toggle_images(self) -> None:
        """Ask before contacting image servers and allow revocation."""
        if self._allowed:
            self.hide_images()
        elif (
            self._entry
            and self._entry.images
            and QMessageBox.question(
                self,
                "Load images?",
                "Image servers will receive your IP address and the image "
                "URLs. Load images for this article?",
                defaultButton=QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        ):
            self._allowed = True
            self._render()

    def images_allowed(self) -> bool:
        """Return whether the active article has permission."""
        return self._allowed

    def hide_images(self) -> None:
        """Revoke permission when the app leaves the foreground."""
        if self._allowed:
            self._allowed = False
            self._render()

    def set_date_display_format(
        self, date_display_format: DateDisplayFormat
    ) -> None:
        """Apply the selected date style to the current article."""
        self._date_display_format = date_display_format
        self._render()

    def clear_preview(self) -> None:
        """Discard the selected article and its resources."""
        self._entry = None
        self._allowed = False
        self._render()
