"""Check the About dialog's contents, link order, and actions."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QAction, QDesktopServices
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from plain_rss.gui import about, feedback


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def _rows(dialog: about.AboutDialog) -> list[str]:
    return [
        button.text().replace("&", "")
        for button in dialog.findChildren(QPushButton)
        if button.objectName().startswith("about")
    ]


def test_links_point_at_the_app_pages() -> None:
    assert [url for *_, url in about.LINKS] == [
        "https://plaintxtoffice.com/apps/plain-rss/",
        "https://plaintxtoffice.com/apps/plain-rss/privacy/",
        "https://plaintxtoffice.com/apps/plain-rss/terms/",
        "https://github.com/PlainTxtOffice/plain-rss/blob/main/docs/"
        "USER_MANUAL.md",
    ]


def test_dialog_shows_name_version_and_rows_in_order(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(feedback, "app_version", lambda _name: "9.8.7")
    dialog = about.AboutDialog("PlainRSS", "plain-rss")

    assert dialog.windowTitle() == "About PlainRSS"
    assert dialog.findChild(QLabel, "aboutName").text() == "PlainRSS"
    assert dialog.findChild(QLabel, "aboutVersion").text() == "Version 9.8.7"
    assert _rows(dialog) == [
        "Website",
        "Privacy Policy",
        "Terms of Service",
        "User Manual",
        "Send Feedback…",
    ]


def test_link_opens_page_or_says_where_to_go(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[str] = []
    result = {"value": True}

    def fake_open(url) -> bool:  # noqa: ANN001
        opened.append(url.toString())
        return result["value"]

    monkeypatch.setattr(QDesktopServices, "openUrl", fake_open)
    dialog = about.AboutDialog("PlainRSS", "plain-rss")
    dialog.findChild(QPushButton, "aboutTermsButton").click()
    assert opened == [about.TERMS_URL]
    assert dialog.error_label.isHidden()

    result["value"] = False
    dialog.findChild(QPushButton, "aboutWebsiteButton").click()
    assert not dialog.error_label.isHidden()
    assert about.WEBSITE_URL in dialog.error_label.text()


def test_send_feedback_row_opens_the_feedback_dialog(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    shown: list[tuple[str, str]] = []
    monkeypatch.setattr(
        feedback,
        "show_feedback_dialog",
        lambda _parent, name, distribution: shown.append((name, distribution)),
    )
    dialog = about.AboutDialog("PlainRSS", "plain-rss")
    dialog.findChild(QPushButton, "aboutFeedbackButton").click()
    assert shown == [("PlainRSS", "plain-rss")]


def test_help_menu_opens_the_about_dialog(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:  # noqa: ANN001
    from plain_rss.config.settings import SettingsRepository
    from plain_rss.domains.feeds.rss import FeedFetcher, SubscriptionRepository
    from plain_rss.domains.library.reader import Library
    from plain_rss.domains.library.store import open_library
    from plain_rss.gui.views.root_window import menus
    from plain_rss.gui.views.root_window.window import RootWindow

    shown: list[str] = []
    monkeypatch.setattr(
        menus, "show_about_dialog", lambda _parent, name, _dist: shown.append(name)
    )
    library = Library(open_library(tmp_path / "library.sqlite3"))
    window = RootWindow(
        SubscriptionRepository(tmp_path / "legacy.json"),
        SettingsRepository(tmp_path / "settings.json"),
        FeedFetcher(),
        library,
    )
    about_action = next(
        action
        for action in window.findChildren(QAction)
        if action.text() == "About PlainRSS"
    )
    about_action.trigger()
    assert shown == ["PlainRSS"]
    window.close()
    library.db.close()


def test_settings_end_with_send_feedback_then_about(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    from plain_rss.config.settings import ReaderSettings
    from plain_rss.gui.views.settings.settings_dialog import SettingsDialog

    opened: list[str] = []
    monkeypatch.setattr(
        feedback,
        "show_feedback_dialog",
        lambda _parent, name, _dist: opened.append(f"feedback {name}"),
    )
    monkeypatch.setattr(
        about,
        "show_about_dialog",
        lambda _parent, name, _dist: opened.append(f"about {name}"),
    )
    dialog = SettingsDialog(ReaderSettings(), None)  # type: ignore[arg-type]
    rows = [
        button.objectName()
        for button in dialog.findChildren(QPushButton)
        if button.objectName().startswith("settings")
    ]
    assert rows[-2:] == ["settingsFeedbackButton", "settingsAboutButton"]

    dialog.findChild(QPushButton, "settingsFeedbackButton").click()
    dialog.findChild(QPushButton, "settingsAboutButton").click()
    assert opened == ["feedback PlainRSS", "about PlainRSS"]


def test_feedback_third_button_opens_the_web_form(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[str] = []
    monkeypatch.setattr(
        QDesktopServices,
        "openUrl",
        lambda url: opened.append(url.toString()) or True,
    )
    dialog = feedback.FeedbackDialog("PlainRSS", "plain-rss")
    button = dialog.findChild(QPushButton, "feedbackWebFormButton")
    assert button.text().replace("&", "") == "Use the Web Form"
    button.click()
    assert opened == ["https://plaintxtoffice.com/feedback/"]


def test_privacy_menu_opens_the_privacy_page(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:  # noqa: ANN001
    from plain_rss.config.settings import SettingsRepository
    from plain_rss.domains.feeds.rss import FeedFetcher, SubscriptionRepository
    from plain_rss.domains.library.reader import Library
    from plain_rss.domains.library.store import open_library
    from plain_rss.gui.views.root_window.window import RootWindow

    opened: list[str] = []
    monkeypatch.setattr(
        QDesktopServices,
        "openUrl",
        lambda url: opened.append(url.toString()) or True,
    )
    library = Library(open_library(tmp_path / "library.sqlite3"))
    window = RootWindow(
        SubscriptionRepository(tmp_path / "legacy.json"),
        SettingsRepository(tmp_path / "settings.json"),
        FeedFetcher(),
        library,
    )
    window.menus.privacy.trigger()
    assert opened == [about.PRIVACY_URL]
    window.close()
    library.db.close()
