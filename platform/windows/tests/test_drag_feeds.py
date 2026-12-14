"""Check dragging subscriptions onto folders and groups in the sidebar."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication

from plain_rss.domains.library.reader import Feed
from plain_rss.domains.library.sections import (
    PODCASTS,
    UNFILED,
    YOUTUBE,
    drop_folder,
)
from plain_rss.gui.views.root_window.panes.subscriptions import (
    FEED_MIME,
    KEY,
    SubscriptionListPane,
)

NEWS = "https://news.example/feed"
SHOW = "https://show.example/feed"
CHANNEL = "https://www.youtube.com/feeds/videos.xml?channel_id=UC123"


def _feed(url: str, folder: str = "", *, podcast: bool = False) -> Feed:
    return Feed(url, url, folder, "", 0, "", "", podcast)


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_a_feed_moves_into_a_folder_and_back_out() -> None:
    folders = ["Design", "Outdoors"]
    assert drop_folder(_feed(NEWS), "folder:Design", folders) == "Design"
    assert drop_folder(_feed(NEWS, "Design"), "folder:Outdoors", folders) == (
        "Outdoors"
    )
    assert drop_folder(_feed(NEWS, "Design"), UNFILED, folders) == ""


def test_a_group_takes_only_feeds_of_its_kind() -> None:
    show = _feed(SHOW, "Design", podcast=True)
    channel = _feed(CHANNEL, "Design")
    assert drop_folder(show, PODCASTS, ["Design"]) == ""
    assert drop_folder(show, UNFILED, ["Design"]) is None
    assert drop_folder(show, YOUTUBE, ["Design"]) is None
    assert drop_folder(channel, YOUTUBE, ["Design"]) == ""
    assert drop_folder(_feed(NEWS, "Design"), PODCASTS, ["Design"]) is None


def test_no_move_where_the_feed_already_is_or_no_folder_exists() -> None:
    assert drop_folder(_feed(NEWS, "Design"), "folder:Design", ["Design"]) is None
    assert drop_folder(_feed(NEWS), UNFILED, []) is None
    assert drop_folder(_feed(NEWS), "folder:Gone", ["Design"]) is None


def _row(pane: SubscriptionListPane, key: str):  # noqa: ANN202
    return next(
        pane.item(i) for i in range(pane.count()) if pane.item(i).data(KEY) == key
    )


def _drop(pane: SubscriptionListPane, url: str, key: str) -> QDropEvent:
    data = QMimeData()
    data.setData(FEED_MIME, url.encode())
    point = QPointF(pane.visualItemRect(_row(pane, key)).center())
    event = QDropEvent(
        point,
        Qt.DropAction.MoveAction,
        data,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    pane.dropEvent(event)
    return event


def test_dropping_on_a_folder_or_its_feed_files_the_feed(
    qapp: QApplication,
) -> None:
    pane = SubscriptionListPane()
    pane.resize(300, 600)
    feeds = [_feed(NEWS), _feed(SHOW, "Outdoors", podcast=True)]
    pane.render_scopes(feeds, ["Design", "Outdoors"], "all")
    pane.show()
    moved: list[tuple[str, str]] = []
    pane.feed_dropped.connect(lambda url, folder: moved.append((url, folder)))

    assert _drop(pane, NEWS, "folder:Design").isAccepted()
    # A drop on a feed row files into that feed's folder.
    _drop(pane, NEWS, SHOW)
    # Unfiled does not take a podcast; nothing moves.
    assert not _drop(pane, SHOW, UNFILED).isAccepted()

    assert moved == [(NEWS, "Design"), (NEWS, "Outdoors")]
    assert pane.drop_target == ""
    pane.close()


def test_only_feed_rows_can_be_dragged(qapp: QApplication) -> None:
    pane = SubscriptionListPane()
    pane.render_scopes([_feed(NEWS, "Design")], ["Design"], "all")
    draggable = Qt.ItemFlag.ItemIsDragEnabled
    assert _row(pane, NEWS).flags() & draggable
    assert not _row(pane, "folder:Design").flags() & draggable
    assert not _row(pane, "all").flags() & draggable
