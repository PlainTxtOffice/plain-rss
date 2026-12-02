"""Read legacy subscriptions and export Windows title and URL lists."""

import json
import logging
import os
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from plain_rss.domains.feeds.models import Subscription

LOGGER = logging.getLogger(__name__)


class SubscriptionRepository:
    """Persist subscriptions in a local JSON file."""

    def __init__(self, path: Path) -> None:
        """Initialize the repository at ``path``."""
        self._path = path

    def load(self, *, strict: bool = False) -> list[Subscription]:
        """Return saved subscriptions, or an empty list on first launch."""
        if not self._path.exists():
            return []

        try:
            raw_subscriptions = json.loads(
                self._path.read_text(encoding="utf-8"),
            )
        except (OSError, json.JSONDecodeError) as error:
            if strict:
                raise
            LOGGER.warning("Could not load subscriptions: %s", error)
            return []

        if not isinstance(raw_subscriptions, list):
            if strict:
                msg = "Expected a list of saved subscriptions."
                raise ValueError(msg)
            LOGGER.warning("Subscription file did not contain a list.")
            return []

        subscriptions: list[Subscription] = []
        for record in raw_subscriptions:
            if not isinstance(record, dict):
                continue
            title = record.get("title")
            url = record.get("url")
            if isinstance(title, str) and isinstance(url, str) and url:
                subscriptions.append(Subscription(title=title, url=url))
        return subscriptions

    def save(self, subscriptions: list[Subscription]) -> None:
        """Write subscriptions to disk."""
        self._write_export(self._path, subscriptions)

    def write_export(
        self,
        path: Path,
        subscriptions: list[Subscription],
    ) -> None:
        """Write subscriptions to a user-selected JSON export path."""
        self._write_export(path, subscriptions)

    @staticmethod
    def _write_export(path: Path, subscriptions: list[Subscription]) -> None:
        """Write subscriptions atomically to ``path``."""
        path.parent.mkdir(parents=True, exist_ok=True)
        contents = json.dumps(
            [asdict(subscription) for subscription in subscriptions],
            indent=2,
            sort_keys=True,
        )
        temporary_path = SubscriptionRepository._write_temporary_contents(
            path,
            contents,
        )
        try:
            temporary_path.replace(path)
        except OSError:
            temporary_path.unlink(missing_ok=True)
            raise

    @staticmethod
    def _write_temporary_contents(path: Path, contents: str) -> Path:
        """Write and flush subscription JSON beside its final destination."""
        with NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(f"{contents}\n")
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        return temporary_path
