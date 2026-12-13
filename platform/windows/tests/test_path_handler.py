"""Tests for where app data is kept and the legacy folder migration."""

import tomllib
from pathlib import Path

from plain_rss.config import path_handler

PROJECT = Path(__file__).resolve().parents[1]


def test_app_data_dir_matches_pyproject() -> None:
    metadata = tomllib.loads(
        (PROJECT / "pyproject.toml").read_text(encoding="utf-8"),
    )

    assert (
        metadata["tool"]["plain-rss"]["app-data-dir"]
        == path_handler.DEFAULT_APP_DATA_DIR_NAME
    )


def test_app_data_dir_has_no_spaces() -> None:
    assert " " not in path_handler.DEFAULT_APP_DATA_DIR_NAME


def _storage(tmp_path: Path, **overrides: object) -> tuple[str, Path]:
    settings: dict = {
        "is_compiled": True,
        "is_portable": True,
        "exe_dir": tmp_path / "usb",
        "user_data_dir": tmp_path / "local" / "plain-rss",
    }
    settings.update(overrides)
    return path_handler.resolve_storage(**settings)


def test_source_runs_keep_data_in_the_project(tmp_path: Path) -> None:
    assert path_handler.STORAGE_MODE == "development"
    assert path_handler.ROOT_DIR == path_handler.DEV_ROOT
    assert _storage(tmp_path, is_compiled=False) == (
        "development",
        path_handler.DEV_ROOT,
    )


def test_installed_build_uses_the_per_user_folder(tmp_path: Path) -> None:
    assert _storage(tmp_path, is_portable=False) == (
        "installed",
        tmp_path / "local" / "plain-rss",
    )
    assert not (tmp_path / "usb").exists()


def test_portable_build_keeps_data_beside_the_executable(
    tmp_path: Path,
) -> None:
    mode, root = _storage(tmp_path)

    assert mode == "portable"
    assert root == tmp_path / "usb" / "plain-rss-data"
    assert root.is_dir()
    assert list(root.iterdir()) == []


def test_portable_build_falls_back_when_its_folder_is_read_only(
    tmp_path: Path,
) -> None:
    assert _storage(tmp_path, is_writable=lambda _: False) == (
        "portable-fallback",
        tmp_path / "local" / "plain-rss",
    )


def test_unwritable_folder_is_reported(tmp_path: Path) -> None:
    blocker = tmp_path / "file.txt"
    blocker.write_text("not a folder", encoding="utf-8")

    assert path_handler.is_writable_dir(tmp_path / "new" / "folder") is True
    assert path_handler.is_writable_dir(blocker / "child") is False


def test_legacy_folder_is_renamed_when_only_it_exists(tmp_path: Path) -> None:
    legacy = tmp_path / "Plain RSS"
    (legacy / "data").mkdir(parents=True)
    (legacy / "data" / "subscriptions.json").write_text("[]", encoding="utf-8")
    current = tmp_path / "plain-rss"

    assert path_handler.migrate_legacy_folder(legacy, current) is True
    assert not legacy.exists()
    assert (current / "data" / "subscriptions.json").read_text(
        encoding="utf-8",
    ) == "[]"


def test_legacy_folder_never_overwrites_current_data(tmp_path: Path) -> None:
    legacy = tmp_path / "Plain RSS"
    legacy.mkdir()
    current = tmp_path / "plain-rss"
    current.mkdir()
    (current / "keep.txt").write_text("current", encoding="utf-8")

    assert path_handler.migrate_legacy_folder(legacy, current) is False
    assert legacy.is_dir()
    assert (current / "keep.txt").read_text(encoding="utf-8") == "current"


def test_missing_legacy_folder_is_ignored(tmp_path: Path) -> None:
    current = tmp_path / "plain-rss"

    assert (
        path_handler.migrate_legacy_folder(tmp_path / "Plain RSS", current)
        is False
    )
    assert not current.exists()


def test_failed_rename_keeps_the_legacy_folder(
    tmp_path: Path,
    monkeypatch,
) -> None:
    legacy = tmp_path / "Plain RSS"
    legacy.mkdir()

    def locked(self: Path, target: Path) -> Path:
        raise PermissionError("in use")

    monkeypatch.setattr(Path, "rename", locked)

    assert (
        path_handler.migrate_legacy_folder(legacy, tmp_path / "plain-rss")
        is False
    )
    assert legacy.is_dir()


def test_exe_dir_is_the_executables_own_folder(tmp_path: Path) -> None:
    """The exe folder is the one holding the executable, not its parent.

    - The portable zip keeps its data inside the unzipped folder, beside the
      executable, not in the folder above it.
    """
    app_folder = tmp_path / "app-1.0.0-portable"
    app_folder.mkdir()

    assert path_handler.resolve_exe_dir(str(app_folder / "App.exe")) == app_folder.resolve()
