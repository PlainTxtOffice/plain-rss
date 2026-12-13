"""Persist the Windows reader library and migrate legacy subscriptions once."""

from __future__ import annotations

import sqlite3
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from plain_rss.domains.feeds.rss import SubscriptionRepository

_SCHEMA = """
CREATE TABLE IF NOT EXISTS folder(name TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS feed(
    url TEXT PRIMARY KEY, title TEXT NOT NULL,
    custom INTEGER NOT NULL DEFAULT 0,
    folder TEXT REFERENCES folder(name) ON UPDATE CASCADE ON DELETE SET NULL,
    retention INTEGER NOT NULL DEFAULT 1, updated TEXT NOT NULL DEFAULT '',
    etag TEXT NOT NULL DEFAULT '', modified TEXT NOT NULL DEFAULT '',
    podcast INTEGER
);
CREATE TABLE IF NOT EXISTS article(
    feed_url TEXT NOT NULL REFERENCES feed(url) ON DELETE CASCADE,
    guid TEXT NOT NULL,
    title TEXT NOT NULL, link TEXT NOT NULL, summary TEXT NOT NULL,
    published TEXT,
    images TEXT NOT NULL, search_text TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    starred INTEGER NOT NULL DEFAULT 0,
    seen REAL NOT NULL DEFAULT 0, PRIMARY KEY(feed_url, guid)
);
"""
SCHEMA_VERSION = 3


def _initialize(
    db: sqlite3.Connection, legacy: SubscriptionRepository | None
) -> None:
    """Create the schema and import subscriptions in a single transaction."""
    db.execute("BEGIN IMMEDIATE")
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version not in range(SCHEMA_VERSION + 1):
        msg = "This library needs a newer version of PlainRSS."
        raise ValueError(msg)
    if version == 0:
        for statement in _SCHEMA.strip().split(";"):
            if statement.strip():
                db.execute(statement)
        if legacy:
            db.executemany(
                "INSERT OR IGNORE INTO feed(url,title,retention,custom) "
                "VALUES(?,?,0,?)",
                [
                    (s.url, s.title, s.title != s.url)
                    for s in legacy.load(strict=True)
                ],
            )
    if version == 1:
        # Version 2 records when each article was first seen, which ranks
        # undated articles for retention. Existing articles all start equal.
        db.execute(
            "ALTER TABLE article ADD COLUMN seen REAL NOT NULL DEFAULT 0"
        )
    if version in {1, 2}:
        # Version 3 records whether a feed is a podcast. NULL means not yet
        # checked; the next download decides.
        db.execute("ALTER TABLE feed ADD COLUMN podcast INTEGER")
    db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    db.commit()


def open_library(
    path: Path | str, legacy: SubscriptionRepository | None = None
) -> sqlite3.Connection:
    """Open the library and import legacy subscriptions on first use."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        _initialize(db, legacy)
        db.execute("SELECT guid FROM article LIMIT 1")
    except (sqlite3.Error, OSError, ValueError):
        db.close()
        raise
    return db
