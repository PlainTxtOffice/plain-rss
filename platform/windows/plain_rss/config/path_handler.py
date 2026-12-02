"""Static/base path constants for development and packaged builds."""

from __future__ import annotations

import os
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from collections.abc import Callable

type StorageMode = Literal[
    "development",
    "portable",
    "portable-fallback",
    "installed",
]

IS_COMPILED = bool(
    globals().get("__compiled__", False) or getattr(sys, "frozen", False),
)
# The repository root in development. In compiled builds this is the bundle
# root, where Nuitka places included data files such as assets/.
DEV_ROOT = Path(__file__).resolve().parents[2]
PYPROJECT_PATH = DEV_ROOT / "pyproject.toml"
DEFAULT_APP_DATA_DIR_NAME = "plain-rss"
# The portable build's data folder, beside the executable. Never derive it
# from the executable's filename, which carries the version.
PORTABLE_DATA_DIR_NAME = f"{DEFAULT_APP_DATA_DIR_NAME}-data"
# Only the onefile build bundles this file, so it marks a portable build.
PORTABLE_MARKER_NAME = "portable.marker"
IS_PORTABLE = IS_COMPILED and (DEV_ROOT / PORTABLE_MARKER_NAME).is_file()
# Builds before 2026-10-28 used this folder name; compiled builds rename it.
LEGACY_APP_DATA_DIR_NAME = "Plain RSS"


def _app_data_dir_name() -> str:
    """Return the per-user data folder name from pyproject.toml if present."""
    try:
        with PYPROJECT_PATH.open("rb") as pyproject_file:
            pyproject = tomllib.load(pyproject_file)
    except (OSError, tomllib.TOMLDecodeError):
        return DEFAULT_APP_DATA_DIR_NAME
    tool_settings = pyproject.get("tool", {}).get("plain-rss", {})
    return str(tool_settings.get("app-data-dir", DEFAULT_APP_DATA_DIR_NAME))


def migrate_legacy_folder(legacy: Path, current: Path) -> bool:
    """Rename a data folder left under an earlier name to the current name.

    - Moves only when the legacy folder exists and the current one does not,
      so it never merges or overwrites data.
    - Leaves the legacy folder in place when the rename fails, and the app
      then starts with a new folder.
    """
    if current.exists() or not legacy.is_dir():
        return False
    try:
        legacy.rename(current)
    except OSError:
        return False
    return True


def resolve_exe_dir() -> Path:
    """Return the folder that holds the launched executable.

    - A onefile build runs from a temporary unpack folder, so sys.executable
      points there; Nuitka's __compiled__.containing_dir and sys.argv[0] point
      at the real executable instead.
    """
    compiled = globals().get("__compiled__")
    containing_dir = getattr(compiled, "containing_dir", None)
    if containing_dir:
        return Path(containing_dir).resolve()
    return Path(sys.argv[0]).resolve().parent


def is_writable_dir(path: Path) -> bool:
    """Return whether the app can create files in the folder.

    - Creates the folder when missing, then writes a temporary probe file,
      because os.access does not reflect Windows folder permissions.
    """
    try:
        path.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=path):
            pass
    except OSError:
        return False
    return True


def resolve_storage(
    *,
    is_compiled: bool,
    is_portable: bool,
    exe_dir: Path,
    user_data_dir: Path,
    is_writable: Callable[[Path], bool] = is_writable_dir,
) -> tuple[StorageMode, Path]:
    """Return the storage mode and root folder for writable app data.

    - Development keeps data in the Windows project folder.
    - Portable builds keep data in one folder beside the executable and fall
      back to the per-user folder when that location is read-only.
    - Installed builds use the per-user folder because Program Files is not
      writable.
    """
    if not is_compiled:
        return "development", DEV_ROOT
    if not is_portable:
        return "installed", user_data_dir
    portable_root = exe_dir / PORTABLE_DATA_DIR_NAME
    if is_writable(portable_root):
        return "portable", portable_root
    return "portable-fallback", user_data_dir


USER_DATA_DIR = (
    Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    / _app_data_dir_name()
)
STORAGE_MODE, ROOT_DIR = resolve_storage(
    is_compiled=IS_COMPILED,
    is_portable=IS_PORTABLE,
    exe_dir=resolve_exe_dir() if IS_COMPILED else DEV_ROOT,
    user_data_dir=USER_DATA_DIR,
)
if ROOT_DIR == USER_DATA_DIR:
    migrate_legacy_folder(
        USER_DATA_DIR.with_name(LEGACY_APP_DATA_DIR_NAME),
        USER_DATA_DIR,
    )

ASSETS_DIR = DEV_ROOT / "assets"
LOGS_DIR = ROOT_DIR / "logs"
EXPORTS_DIR = ROOT_DIR / "exports"
BACKUPS_DIR = EXPORTS_DIR / "backups"
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
