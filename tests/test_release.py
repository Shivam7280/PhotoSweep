"""Release metadata and cache invalidation checks using only synthetic data."""

import os
import tomllib
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from photosweep.scanner import Media
from photosweep.timeline import reconcile
from photosweep.window import Window

ROOT = Path(__file__).resolve().parents[1]


def test_release_metadata():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["license"] == "GPL-3.0-only"
    assert "Version 3, 29 June 2007" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert f'#define AppVersion "{project["version"]}"' in (ROOT / "tools/installer.iss").read_text()
    assert f'PhotoSweep-{project["version"]}-Windows-x64' in (ROOT / "tools/build.ps1").read_text()
    assert (ROOT / "src/photosweep/layout.onnx").stat().st_size > 0


def test_export_cache_tracks_timeline(tmp_path):
    app = QApplication.instance() or QApplication([])
    w = Window(tmp_path / "temporary.db")
    item = Media("IMG_20250101.jpg", "Photo", 512)
    w.exports.reset([item], (tmp_path,))
    assert not w.exports.model.files
    w.nav.button(7).click()
    original = w.exports.model.files
    assert original[0].relative == item.path
    assert not w.exports.sync() and original is w.exports.model.files
    w.timeline.display([reconcile(item, {}, "", [])])
    assert w.exports.sync()
    assert w.exports.model.files[0].relative == "2025/01/IMG_20250101.jpg"
    w.timeline.layout_choice.setCurrentIndex(1)
    assert w.exports.sync()
    assert w.exports.model.files[0].relative == "2025/01/01/IMG_20250101.jpg"
    w.timeline.table.selectRow(0)
    w.timeline.choice.activated.emit(w.timeline.choice.count() - 1)
    assert w.exports.sync()
    assert w.exports.model.files[0].relative == "Undated/IMG_20250101.jpg"
    w.close()
    app.processEvents()


def test_setup_identity_and_version():
    installer = (ROOT / "tools/installer.iss").read_text()
    harness = (ROOT / "tools/test-installer.ps1").read_text()
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    assert f'$candidate = "{version}"' in harness
    identifier = "E4555954-5D55-4C07-91D7-F15A94ECAB45"
    assert identifier in installer and identifier in harness
    assert "PrivilegesRequired=lowest" in installer
    assert "[UninstallDelete]" not in installer


def test_release_guardrails():
    import runpy
    import pytest

    validate = runpy.run_path(str(ROOT / "tools/source_release.py"))["validate"]
    for path in ["dist/setup.exe", "../personal.jpg", ".env", "uploads/x.png", "tools/notes.txt"]:
        with pytest.raises(ValueError):
            validate(path, b"test")
    with pytest.raises(ValueError):
        validate("README.md", b"ghp_" + b"A" * 36)
    validate("LICENSE", (ROOT / "LICENSE").read_bytes())
