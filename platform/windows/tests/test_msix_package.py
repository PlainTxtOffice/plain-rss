"""Check that the Store package's taskbar icon is drawn without a tile.

Windows finds the "unplated" icon variants only through the package's
resources.pri. Packages up to 1.1.1 had no resources.pri, so the taskbar drew
Square44x44Logo.png on an accent-colored tile that showed through the icon's
rounded corners.
"""

import re
import zipfile
from pathlib import Path

import pytest

WINDOWS_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = WINDOWS_ROOT / "scripts" / "msix" / "build_msix.ps1"
PYPROJECT = WINDOWS_ROOT / "pyproject.toml"
# Sizes the taskbar, Start and title bar ask for at the common display scales.
TASKBAR_SIZES = (16, 24, 32, 48, 256)
# The Store packaging script stays out of the public GitHub copy.
needs_script = pytest.mark.skipif(
    not SCRIPT.is_file(), reason="build_msix.ps1 is not in this checkout"
)


@needs_script
def test_build_script_makes_a_resource_index() -> None:
    text = SCRIPT.read_text(encoding="utf-8")

    assert "makepri" in text
    assert "resources.pri" in text
    assert "_altform-lightunplated" in text


@needs_script
def test_build_script_renders_every_taskbar_size() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    sizes_line = re.search(r"foreach \(\$size in ([\d, ]+)\)", text)

    assert sizes_line is not None
    sizes = {int(size) for size in sizes_line.group(1).split(",")}
    assert set(TASKBAR_SIZES) <= sizes


def _built_package() -> Path:
    version = re.search(
        r'(?m)^version\s*=\s*"([\d.]+)"', PYPROJECT.read_text(encoding="utf-8")
    )
    assert version is not None
    return WINDOWS_ROOT / "build" / "msix" / f"plain-rss-{version.group(1)}.msix"


def test_built_package_holds_the_index_and_unplated_icons() -> None:
    package = _built_package()
    if not package.is_file():
        pytest.skip(f"{package.name} is not built")
    with zipfile.ZipFile(package) as archive:
        names = {name.lower() for name in archive.namelist()}

    assert "resources.pri" in names
    for size in TASKBAR_SIZES:
        for form in ("unplated", "lightunplated"):
            name = f"assets/square44x44logo.targetsize-{size}_altform-{form}.png"
            assert name in names
