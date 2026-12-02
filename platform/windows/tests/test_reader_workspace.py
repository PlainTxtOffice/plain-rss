"""Exercise the Windows reading workflow with an isolated offline library."""

from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QMessageBox

from plain_rss.config.settings import SettingsRepository
from plain_rss.domains.feeds.rss import FeedFetcher, SubscriptionRepository, parse_feed
from plain_rss.domains.library.reader import Library
from plain_rss.domains.library.store import open_library
from plain_rss.gui.views.root_window.window import RootWindow


def test_reader_search_stars_and_private_images(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    library = Library(open_library(tmp_path / "library.sqlite3"))
    url = "https://example.test/feed"
    content = b"""<rss><channel><title>Science</title>
        <item><title>First</title><description><![CDATA[<img src="https://example.test/photo.png">Moon]]></description></item>
        <item><title>Second</title></item></channel></rss>"""
    library.merge(url, parse_feed(content, url), 200, adding=True)
    window = RootWindow(SubscriptionRepository(tmp_path / "legacy.json"), SettingsRepository(tmp_path / "settings.json"), FeedFetcher(), library)
    window.show()
    app.processEvents()
    window.workspace.search.setText("moon")
    assert window._articles_pane.topLevelItemCount() == 1
    preview = window._preview_pane
    with patch.object(preview._images, "fetch") as fetch:
        window._articles_pane.setCurrentItem(window._articles_pane.topLevelItem(0))
        assert len(library.entries("unread", "")) == 1
        fetch.assert_not_called()
        window.menus.star.trigger()
        assert library.entries("starred", "")[0].title == "First"
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            window.menus.images.trigger()
        fetch.assert_called_once()
        window.backgrounded()
        assert not preview.images_allowed()
        assert "reader-image:" not in preview.toHtml()
    window.close()
    library.db.close()
