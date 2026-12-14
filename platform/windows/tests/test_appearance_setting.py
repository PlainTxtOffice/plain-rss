"""Check the saved Appearance choice: System, Light, or Dark."""

import json
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from plain_rss.config.settings import ReaderSettings, SettingsRepository


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_appearance_is_saved_and_loaded(tmp_path: Path) -> None:
    repository = SettingsRepository(tmp_path / "settings.json")
    assert repository.load().appearance == "system"
    repository.save(ReaderSettings(appearance="dark"))
    assert repository.load().appearance == "dark"


def test_unknown_appearance_falls_back_to_system(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    SettingsRepository(path).save(ReaderSettings())
    data = json.loads(path.read_text(encoding="utf-8"))
    data["appearance"] = "purple"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert SettingsRepository(path).load().appearance == "system"


def test_dialog_offers_system_light_and_dark(qapp: QApplication) -> None:
    from plain_rss.gui.views.settings.settings_dialog import SettingsDialog

    dialog = SettingsDialog(ReaderSettings(appearance="light"), None)  # type: ignore[arg-type]
    choices = dialog.appearance.buttons()
    assert [choice.text() for choice in choices] == ["System", "Light", "Dark"]
    assert dialog.appearance.checkedButton().text() == "Light"
    choices[2].click()
    assert dialog.settings().appearance == "dark"
    assert dialog.version.text().startswith("PlainRSS ")


def test_dropdowns_open_and_close_without_sliding(qapp: QApplication) -> None:
    from PySide6.QtCore import Qt

    from plain_rss.gui.app import turn_off_glitchy_effects

    qapp.setEffectEnabled(Qt.UIEffect.UI_AnimateCombo, True)
    turn_off_glitchy_effects(qapp)
    assert not qapp.isEffectEnabled(Qt.UIEffect.UI_AnimateCombo)
