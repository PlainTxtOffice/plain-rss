"""Show the app's icon, name, version, and links to its pages."""

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from plain_rss.gui import feedback

WEBSITE_URL = "https://plaintxtoffice.com/apps/plain-rss/"
PRIVACY_URL = f"{WEBSITE_URL}privacy/"
TERMS_URL = f"{WEBSITE_URL}terms/"
MANUAL_URL = (
    "https://github.com/PlainTxtOffice/plain-rss/blob/main/docs/USER_MANUAL.md"
)
# Every Plain Text Office app lists its pages in this order, then Send
# Feedback.
LINKS = (
    ("&Website", "aboutWebsiteButton", WEBSITE_URL),
    ("&Privacy Policy", "aboutPrivacyButton", PRIVACY_URL),
    ("&Terms of Service", "aboutTermsButton", TERMS_URL),
    ("User &Manual", "aboutManualButton", MANUAL_URL),
)
ICON_SIZE = 64
_OPEN_FAILURE = "The page couldn't be opened. Visit {url} in your browser."


def version_text(version: str) -> str:
    """Return the version line, such as ``Version 1.1.2``."""
    return f"Version {version}"


class AboutDialog(QDialog):
    """Show PlainRSS's identity and open its pages or the feedback dialog."""

    def __init__(
        self,
        app_name: str,
        distribution: str,
        parent: QWidget | None = None,
    ) -> None:
        """Build the dialog for the named app and its package distribution."""
        super().__init__(parent)
        self._app_name = app_name
        self._distribution = distribution
        self.setWindowTitle(f"About {app_name}")
        layout = QVBoxLayout(self)
        icon = QLabel(self)
        icon.setObjectName("aboutIcon")
        pixmap = QApplication.windowIcon().pixmap(ICON_SIZE, ICON_SIZE)
        icon.setPixmap(pixmap)
        icon.setVisible(not pixmap.isNull())
        layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignHCenter)
        name = QLabel(app_name, self)
        name.setObjectName("aboutName")
        font = name.font()
        font.setPointSizeF(font.pointSizeF() * 1.3)
        font.setBold(True)
        name.setFont(font)
        layout.addWidget(name, 0, Qt.AlignmentFlag.AlignHCenter)
        version = QLabel(version_text(feedback.app_version(distribution)), self)
        version.setObjectName("aboutVersion")
        version.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        layout.addWidget(version, 0, Qt.AlignmentFlag.AlignHCenter)
        for label, object_name, url in LINKS:
            button = QPushButton(label, self)
            button.setObjectName(object_name)
            button.setToolTip(url)
            button.clicked.connect(
                lambda _checked=False, url=url: self._open(url)
            )
            layout.addWidget(button)
        send = QPushButton("Send &Feedback…", self)
        send.setObjectName("aboutFeedbackButton")
        send.clicked.connect(self._send_feedback)
        layout.addWidget(send)
        self.error_label = QLabel(self)
        self.error_label.setObjectName("aboutError")
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("color: #c42b1c;")
        self.error_label.hide()
        layout.addWidget(self.error_label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _open(self, url: str) -> None:
        """Open a page in the browser, or say where to find it."""
        if QDesktopServices.openUrl(QUrl(url)):
            self.error_label.hide()
            return
        self.error_label.setText(_OPEN_FAILURE.format(url=url))
        self.error_label.show()

    def _send_feedback(self) -> None:
        """Open the feedback dialog on top of this one."""
        feedback.show_feedback_dialog(self, self._app_name, self._distribution)


def show_about_dialog(
    parent: QWidget | None, app_name: str, distribution: str
) -> None:
    """Show the About dialog modally and release it afterwards."""
    dialog = AboutDialog(app_name, distribution, parent)
    dialog.exec()
    dialog.deleteLater()
