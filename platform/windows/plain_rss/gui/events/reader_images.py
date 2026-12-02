"""Fetch consented raster images into article-scoped memory."""

from __future__ import annotations

from PySide6.QtCore import (
    QBuffer,
    QByteArray,
    QIODevice,
    QObject,
    QSize,
    Qt,
    QUrl,
    Signal,
)
from PySide6.QtGui import QImage, QImageReader
from PySide6.QtNetwork import (
    QNetworkAccessManager,
    QNetworkReply,
    QNetworkRequest,
)

MAX_BYTES = 5_000_000
MAX_PIXELS = 24_000_000
DISPLAY_SIZE = 800


class ReaderImages(QObject):
    """Cancel outstanding requests when the current article loses permission."""

    ready = Signal(str, QImage)

    def __init__(self, parent: QObject) -> None:
        """Create an in-memory network client without cookie persistence."""
        super().__init__(parent)
        self.network = QNetworkAccessManager(self)
        self.pending: dict[QNetworkReply, str] = {}

    def clear(self) -> None:
        """Discard pending results before aborting the network replies."""
        replies = list(self.pending)
        self.pending.clear()
        for reply in replies:
            reply.abort()

    def fetch(self, address: str, resource: str) -> None:
        """Download only a bounded web image under a private resource name."""
        request = QNetworkRequest(QUrl(address))
        request.setTransferTimeout(15_000)
        for attribute in (
            QNetworkRequest.Attribute.CookieLoadControlAttribute,
            QNetworkRequest.Attribute.CookieSaveControlAttribute,
            QNetworkRequest.Attribute.AuthenticationReuseAttribute,
        ):
            request.setAttribute(attribute, QNetworkRequest.LoadControl.Manual)
        request.setMaximumRedirectsAllowed(3)
        reply = self.network.get(request)
        reply.setReadBufferSize(MAX_BYTES + 1)
        self.pending[reply] = resource
        reply.readyRead.connect(lambda: self._check_size(reply))
        reply.finished.connect(lambda: self._finish(reply))

    @staticmethod
    def _check_size(reply: QNetworkReply) -> None:
        """Abort as soon as the buffered response exceeds the allowed size."""
        if reply.bytesAvailable() > MAX_BYTES:
            reply.abort()

    def _finish(self, reply: QNetworkReply) -> None:
        """Decode bounded raster data only while permission remains active."""
        resource = self.pending.pop(reply, "")
        reply.deleteLater()
        if not resource or reply.error() != QNetworkReply.NetworkError.NoError:
            return
        payload = reply.readAll()
        if len(payload.data()) > MAX_BYTES:
            return
        buffer = QBuffer()
        buffer.setData(payload)
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        reader = QImageReader(buffer)
        if reader.format() not in [
            QByteArray(f) for f in (b"png", b"jpeg", b"gif", b"webp")
        ]:
            return
        size = reader.size()
        if not size.isValid() or size.width() * size.height() > MAX_PIXELS:
            return
        if max(size.width(), size.height()) > DISPLAY_SIZE:
            reader.setScaledSize(
                size.scaled(
                    QSize(DISPLAY_SIZE, DISPLAY_SIZE),
                    Qt.AspectRatioMode.KeepAspectRatio,
                )
            )
        image = reader.read()
        if not image.isNull():
            self.ready.emit(resource, image)
