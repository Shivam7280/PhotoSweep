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


def test_online_payload(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import online

    entries = online.inventory()
    assert not any(name.endswith((".exe", ".dll", ".whl", ".pyd")) for name in entries)
    assert {p.stem for p in (ROOT / "src/photosweep").glob("*.py")} == set(online.MODULES)
    assert "tools/windows-runtime.txt" not in entries and "tools/provision.py" not in entries
    assert "licenses/Inno-Setup.txt" in entries
    assert "tools/preflight.py" in entries
    previous = {line.split("  ")[1] for line in (ROOT / "tools/upgrade-080.txt").read_text().splitlines()}
    installed = {name.removeprefix("src/").removeprefix("tools/").replace("licenses/", "notices/")
                 for name in entries if name not in {"tools/preflight.py", "tools/upgrade-080.txt"}}
    assert installed - previous == {"notices/Inno-Setup.txt"}
    assert "licenses/LGPL-3.0.txt" in entries
    setup = (ROOT / "tools/online.iss").read_text(encoding="utf-8-sig")
    assert f'#define AppVersion "{online.VERSION}"' in setup
    assert "external" not in setup and "PrivilegesRequired=lowest" in setup
    assert "DOWNLOAD" not in setup and "[UninstallDelete]" not in setup
    assert "UninstallLogMode=append" in setup and "UsePreviousAppDir=yes" in setup
    assert "C4B9D929-B060-4DA0-A329-CC950EF0274A" in setup
    assert "provision.py" not in setup
    assert "pip" not in (ROOT / "tools/preflight.py").read_text()
    assert "candidate" not in setup
    assert all("*" not in line
               for line in setup.splitlines() if line.startswith("Source:"))
    online.validate("tools/test-online.ps1", (ROOT / "tools/test-online.ps1").read_bytes())
    online.validate("tools/online.iss", setup.encode())


def test_windows_lock_rejects_changes(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    from online import check_lock
    from wheel_audit import inspect_wheels
    import pytest

    lock = (ROOT / "tools/windows-runtime.txt").read_text()
    check_lock(lock)
    for bad in (lock.replace("files.pythonhosted.org", "example.org", 1),
                lock.replace("sha256:", "sha1:", 1), lock + lock, lock.splitlines()[0],
                lock.replace("av-19.1.0-", "av-18.0.0-"), lock + "--extra-index-url https://example.org"):
        with pytest.raises(ValueError):
            check_lock(bad)
    with pytest.raises(ValueError, match="directory"):
        inspect_wheels(tmp_path)
    for line in lock.splitlines():
        (tmp_path / line.split()[2].split("/")[-1]).write_bytes(b"invalid wheel")
    with pytest.raises(ValueError, match="checksum"):
        inspect_wheels(tmp_path)


def test_upgrade_preserves_conflicts(tmp_path, monkeypatch):
    import hashlib
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    from preflight import check_upgrade

    root = tmp_path / "App"
    (root / "notices").mkdir(parents=True)
    (root / "runtime").mkdir()
    for name in ["unins000.exe", "unins000.dat", "launcher.py"]:
        (root / name).write_bytes(b"old")
    manifest = hashlib.sha256(b"old").hexdigest() + "  launcher.py"
    check_upgrade(root, manifest)
    notice = root / "notices/Inno-Setup.txt"
    notice.write_bytes(b"existing")
    with pytest.raises(ValueError, match="conflict"):
        check_upgrade(root, manifest)
    assert notice.read_bytes() == b"existing"
    notice.rename(tmp_path / "saved.txt")
    launcher = root / "launcher.py"
    launcher.write_bytes(b"edited")
    with pytest.raises(ValueError, match="Changed"):
        check_upgrade(root, manifest)
    assert launcher.read_bytes() == b"edited"
    launcher.write_bytes(b"old")
    outside = tmp_path / "outside"
    outside.hardlink_to(launcher)
    with pytest.raises(ValueError, match="type"):
        check_upgrade(root, manifest)
    assert outside.read_bytes() == b"old"


def test_setup_rejects_linked_folder(monkeypatch, tmp_path):
    import pytest
    import subprocess

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    from preflight import check_path

    old = tmp_path / "real"
    old.mkdir()
    link = tmp_path / "link"
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(old)], check=True)
    else:
        link.symlink_to(old, target_is_directory=True)
    with pytest.raises(ValueError, match="Linked"):
        check_path(link / "subdir")


def test_installer_engine_and_notice(monkeypatch, tmp_path):
    import hashlib
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import online

    assert online.ENGINE["license.txt"] == online.inventory()["licenses/Inno-Setup.txt"]
    assert {"Setup.e32", "SetupLdr.e32", "Setup.e64", "SetupLdr.e64"} <= online.ENGINE.keys()
    test_compiler = tmp_path / "ISCC.exe"
    test_compiler.write_bytes(b"fixture")
    loader = tmp_path / "SetupLdr.e32"
    loader.write_bytes(b"fixture")
    digest = hashlib.sha256(b"fixture").hexdigest()
    monkeypatch.setattr(online, "ENGINE", {test_compiler.name: digest, loader.name: digest})
    online.check_engine(test_compiler)
    loader.write_bytes(b"modified")
    with pytest.raises(ValueError, match="SetupLdr"):
        online.check_engine(test_compiler)


def test_release_text_and_source_boundary(monkeypatch):
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import source_release as package

    notes = (ROOT / "RELEASE_NOTES.md").read_text(encoding="utf-8")
    assert notes.splitlines()[0] == f"# PhotoSweep v{package.VERSION}"
    assert f"{package.PREFIX}-source.zip" in notes
    assert "0.8.0-source.zip" not in notes
    for path in ("tools/provision.exe", "build/online/inventory.json",
                 "dist/private/setup.exe", "tools/native.dll", "tools/packages.whl"):
        with pytest.raises(ValueError):
            package.validate(path, b"binary")
    package.validate("licenses/Inno-Setup.txt", (ROOT / "licenses/Inno-Setup.txt").read_bytes())
