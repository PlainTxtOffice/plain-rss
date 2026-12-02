"""Query and update subscriptions, folders and saved reading state."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING

from plain_rss.domains.feeds.opml import Outline, folder_name
from plain_rss.domains.feeds.rss import FeedEntry, Subscription

if TYPE_CHECKING:
    import sqlite3
    from collections.abc import Iterable

    from plain_rss.domains.feeds.rss import ParsedFeed


@dataclass(frozen=True)
class Feed(Subscription):
    """A subscription with its folder, refresh metadata and unread count."""

    folder: str
    updated: str
    unread: int
    etag: str
    modified: str


class Library:
    """Make each user operation and feed merge a single transaction."""

    def __init__(self, db: sqlite3.Connection) -> None:
        """Use a connection owned by the UI thread."""
        self.db = db

    def feeds(self, order: str = "Title") -> list[Feed]:
        """List feeds in the requested sidebar order."""
        rows = self.db.execute("""
            SELECT f.title, f.url, coalesce(f.folder,'') folder, f.updated,
                count(a.guid) unread, f.etag, f.modified FROM feed f
            LEFT JOIN article a ON a.feed_url=f.url AND a.is_read=0
            GROUP BY f.url
            ORDER BY f.title COLLATE NOCASE, f.url
        """)
        feeds = [Feed(**row) for row in rows]
        if order == "Unread count":
            feeds.sort(key=lambda f: f.unread, reverse=True)
        elif order == "Recently refreshed":
            feeds.sort(key=lambda f: f.updated, reverse=True)
        return feeds

    def folders(self) -> list[str]:
        """List named folders including empty folders."""
        return [
            r[0]
            for r in self.db.execute(
                "SELECT name FROM folder ORDER BY name COLLATE NOCASE"
            )
        ]

    def save_folder(self, name: str, previous: str = "") -> str:
        """Create or rename a folder with a unique case-insensitive name."""
        name = folder_name(name)
        if any(
            f != previous and f.casefold() == name.casefold()
            for f in self.folders()
        ):
            msg = "That folder already exists."
            raise ValueError(msg)
        with self.db:
            if previous:
                self.db.execute(
                    "UPDATE folder SET name=? WHERE name=?", (name, previous)
                )
            else:
                self.db.execute("INSERT INTO folder VALUES(?)", (name,))
        return name

    def remove_folder(self, name: str) -> None:
        """Unfile the folder's feeds and remove the folder."""
        with self.db:
            self.db.execute("DELETE FROM folder WHERE name=?", (name,))

    def import_feeds(self, outlines: list[Outline]) -> None:
        """Save all imported subscriptions before any refresh is attempted."""
        folders = {name.casefold(): name for name in self.folders()}
        with self.db:
            for outline in outlines:
                folder = folders.setdefault(
                    outline.folder.casefold(), outline.folder
                )
                if folder:
                    self.db.execute(
                        "INSERT OR IGNORE INTO folder VALUES(?)", (folder,)
                    )
                self.db.execute(
                    "INSERT OR IGNORE INTO feed(url,title,folder,custom) "
                    "VALUES(?,?,?,?)",
                    (
                        outline.url,
                        outline.title,
                        folder or None,
                        outline.title != outline.url,
                    ),
                )

    def move_feed(self, url: str, folder: str) -> None:
        """Assign a subscription to a folder or Unfiled."""
        with self.db:
            self.db.execute(
                "UPDATE feed SET folder=? WHERE url=?", (folder or None, url)
            )

    def rename_feed(self, url: str, title: str) -> None:
        """Keep a user-chosen label across subsequent publisher updates."""
        if title.strip():
            with self.db:
                self.db.execute(
                    "UPDATE feed SET title=?,custom=1 WHERE url=?",
                    (title.strip(), url),
                )

    def remove_feed(self, url: str) -> None:
        """Delete one subscription and all of its saved articles."""
        with self.db:
            self.db.execute("DELETE FROM feed WHERE url=?", (url,))

    def entries(self, scope: str, query: str) -> tuple[FeedEntry, ...]:
        """Read the articles matching a library scope and search term."""
        clauses = {
            "unread": "AND NOT a.is_read",
            "starred": "AND a.starred",
            "unfiled": "AND f.folder IS NULL",
            "all": "",
        }
        args: tuple[str, ...] = ()
        clause = clauses.get(scope)
        if clause is None:
            clause = (
                "AND f.folder=?"
                if scope.startswith("folder:")
                else "AND f.url=?"
            )
            args = (scope.removeprefix("folder:"),)
        # Only fixed clauses above enter SQL; user input is bound separately.
        rows = self.db.execute(
            "SELECT f.title feed_title,a.* FROM article a "  # noqa: S608
            "JOIN feed f ON f.url=a.feed_url WHERE 1 " + clause,
            args,
        )
        term = query.strip().casefold()
        return tuple(
            FeedEntry(**{**row, "images": tuple(json.loads(row["images"]))})
            for row in rows
            if not term
            or term in row["title"].casefold()
            or term in row["search_text"].casefold()
        )

    def mark(
        self,
        entries: Iterable[FeedEntry],
        *,
        read: bool | None = None,
        star: bool | None = None,
    ) -> None:
        """Change read or starred state for the specified feed-scoped IDs."""
        with self.db:
            self.db.executemany(
                """UPDATE article SET is_read=coalesce(?,is_read),
                starred=coalesce(?,starred) WHERE feed_url=? AND guid=?""",
                ((read, star, e.feed_url, e.guid) for e in entries),
            )

    def merge(
        self, url: str, parsed: ParsedFeed, limit: int, *, adding: bool = False
    ) -> None:
        """Merge by publisher ID and retain reading state and older articles."""
        with self.db:
            if adding:
                self.db.execute(
                    "INSERT INTO feed(url,title) VALUES(?,?)",
                    (url, parsed.title),
                )
            self.db.execute(
                "UPDATE feed SET updated=strftime('%Y-%m-%dT%H:%M:%fZ','now') "
                "WHERE url=?",
                (url,),
            )
            if not parsed.unchanged:
                self.db.execute(
                    "UPDATE feed SET title=CASE WHEN custom THEN title "
                    "ELSE ? END, etag=?,modified=? WHERE url=?",
                    (parsed.title, parsed.etag, parsed.modified, url),
                )
                self.db.executemany(
                    """INSERT INTO article(feed_url,guid,title,link,summary,
                    published,images,search_text) VALUES(?,?,?,?,?,?,?,?)
                    ON CONFLICT(feed_url,guid) DO UPDATE SET
                    title=excluded.title,
                    link=coalesce(nullif(excluded.link,''),article.link),
                    summary=coalesce(nullif(excluded.summary,''),article.summary),
                    published=coalesce(excluded.published,article.published),
                    images=CASE WHEN excluded.summary=''
                        AND excluded.images='[]'
                        THEN article.images ELSE excluded.images END,
                    search_text=coalesce(nullif(excluded.search_text,''),
                        article.search_text)""",
                    (
                        (
                            url,
                            e.guid,
                            e.title,
                            e.link,
                            e.summary,
                            e.published,
                            json.dumps(e.images),
                            e.search_text,
                        )
                        for e in parsed.entries
                    ),
                )
            self._trim(url, limit)

    def _trim(self, url: str, limit: int) -> None:
        """Keep the newest unstarred articles in retention-enabled feeds."""
        self.db.execute(
            """DELETE FROM article WHERE rowid IN (
            SELECT a.rowid FROM article a JOIN feed f ON f.url=a.feed_url
            WHERE f.url=? AND f.retention AND NOT a.starred
            ORDER BY published DESC,guid
            LIMIT -1 OFFSET ?)""",
            (url, limit),
        )

    def apply_limit(self, limit: int) -> None:
        """Enable retention on all feeds and remove excess unstarred entries."""
        with self.db:
            self.db.execute("UPDATE feed SET retention=1")
            for feed in self.feeds():
                self._trim(feed.url, limit)
