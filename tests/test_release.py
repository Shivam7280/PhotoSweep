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
                 for name in entries if name not in online.SETUP_ONLY}
    assert "MIGRATION.md" in installed
    installed.remove("MIGRATION.md")
    installed.remove("photosweep/capture.py")
    assert installed - previous == {"notices/Inno-Setup.txt"}
    baseline = (ROOT / "tools/upgrade-081.txt").read_text("ascii").splitlines()
    assert {line.split("  ")[1] for line in baseline} == installed
    assert len(baseline) == len(installed)
    assert entries["tools/upgrade-081.txt"] == "ab20e666c8d930a0ff95f6c4147488ae97751640be4d684a22a6a96cdbc36e96"
    current = (ROOT / "tools/upgrade-082.txt").read_text("ascii").splitlines()
    assert {line.split("  ")[1] for line in current} == installed
    assert len(current) == len(installed)
    assert entries["tools/upgrade-082.txt"] == "1fbd5832e20fc936d7dfe35e4ee6bc4acd685275380dc7877824fa5e1f9761c7"
    latest = (ROOT / "tools/upgrade-083.txt").read_text("ascii").splitlines()
    assert {line.split("  ")[1] for line in latest} == installed
    assert len(latest) == len(installed)
    assert entries["tools/upgrade-083.txt"] == "a19bfd548f783a2cac19823855f4be169d363a419ff6beab187b32977833ab86"
    guides = {
        "0.8.4": "1b159051d5db5854216ad4446984d12b2a542eecf579b29972ea03756b06d675",
        "0.8.5": "e03d270b023ed306f59c445041f0243494a7b788a0b3df638ead49f53a49c6bd",
    }
    setup = (ROOT / "tools/online.iss").read_text(encoding="utf-8-sig")
    assert f'#define AppVersion "{online.VERSION}"' in setup
    for version, expected in guides.items():
        name = "upgrade-" + version.replace(".", "") + ".txt"
        owned = (ROOT / "tools" / name).read_text("ascii").splitlines()
        assert {line.split("  ")[1] for line in owned} == installed | {"MIGRATION.md"}
        assert len(owned) == len(installed) + 1
        assert entries["tools/" + name] == expected
        assert f"PreviousVersion = '{version}'" in setup
        assert f'Source: "{name}"; Flags: dontcopy' in setup
        assert f"ExtractTemporaryFile('{name}')" in setup
    assert "licenses/LGPL-3.0.txt" in entries
    assert "external" not in setup and "PrivilegesRequired=lowest" in setup
    assert "DOWNLOAD" not in setup and "[UninstallDelete]" not in setup
    assert "VersionInfoProductName=PhotoSweep\n" in setup
    assert "FindFirst(AddBackslash(Folder) + 'unins000.msg'" in setup
    harness = (ROOT / "tools/test-online.ps1").read_text()
    assert "if ($signed) { $expected += 'unins000.msg' }" in harness
    assert "-Refusal 'message_conflict'" in harness
    assert "VersionInfoProductVersion={#AppVersion}.0" in setup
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


def test_signing_requires_explicit_options(monkeypatch, tmp_path):
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    from online import signing_options
    import source_release

    tool = tmp_path / "SDK tools" / "signtool.exe"
    tool.parent.mkdir()
    tool.write_bytes(b"synthetic test double, never executed")
    signer = "A" * 40
    endpoint = "https://tsa.example.org/rfc3161"
    assert signing_options(None, None, None) == []
    for invalid in [(None, signer, endpoint), (tool, None, endpoint),
                    (tool, signer, None), (tool, "invalid", endpoint),
                    (tool, signer, "http://example.org"),
                    (tool, signer, endpoint + " $f"),
                    (tool, signer, endpoint + "?secret=fixture")]:
        with pytest.raises(ValueError):
            signing_options(*invalid)
    define, command = signing_options(tool, signer, endpoint)
    assert define == "--define=PhotoSweepSign"
    assert f"$q{tool}$q" in command
    assert "/fd SHA256" in command and f"/tr {endpoint} /td SHA256 $f" in command
    assert "/sha1 " + signer in command and "/a " not in command
    setup = (ROOT / "tools/online.iss").read_text()
    assert "#ifdef PhotoSweepSign" in setup
    assert "SignTool=PhotoSweepStore" in setup and "SignedUninstaller=yes" in setup
    source_release.validate("tools/verify-signature.ps1", (ROOT / "tools/verify-signature.ps1").read_bytes())


def test_upgrade_rejects_linked_uninstall_files(tmp_path, monkeypatch):
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    from preflight import check_upgrade

    for name in ("unins000.exe", "unins000.dat"):
        root = tmp_path / name
        root.mkdir()
        (root / "runtime").mkdir()
        original = tmp_path / (name + ".original")
        original.write_bytes(b"synthetic content")
        for other in ("unins000.exe", "unins000.dat"):
            if name == other:
                (root / other).hardlink_to(original)
            else:
                (root / other).write_bytes(b"test")
        with pytest.raises(ValueError, match="file type"):
            check_upgrade(root, "")
        assert original.read_bytes() == b"synthetic content"


def test_store_profile_fails_closed(tmp_path, monkeypatch):
    import json
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import online

    tool = tmp_path / "signtool.exe"
    tool.write_bytes(b"synthetic")
    profile = tmp_path / "profile.json"
    data = {"store": "CurrentUser/My", "certificate": None, "timestamp": None, "sign_tool": str(tool)}
    profile.write_text(json.dumps(data))
    inputs = online.store_settings(profile)
    assert inputs == (tool, None, None)
    with pytest.raises(ValueError):
        online.signing_options(*inputs)

    ready = {**data, "certificate": "B" * 40, "timestamp": "https://tsa.example.org/rfc3161"}
    profile.write_text(json.dumps(ready))
    _, command = online.signing_options(*online.store_settings(profile))
    assert "/s My /sha1 " in command and "/sm " not in command
    for invalid in [{"password": "fixture"}, {"store": "LocalMachine/My"},
                    {"certificate": "wrong"}, {"timestamp": "https://host:65536/path"},
                    {"timestamp": "https://bad..name/path"}, {"timestamp": False}]:
        profile.write_text(json.dumps({**ready, **invalid}))
        with pytest.raises(ValueError):
            online.store_settings(profile)


def test_approval_check_precedes_compilation(tmp_path, monkeypatch):
    import subprocess
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import online

    tool = tmp_path / "signtool.exe"
    tool.write_bytes(b"synthetic")
    monkeypatch.setattr(online, "check_engine", lambda _: None)
    calls = []

    def fail_check(command, check):
        calls.append(command)
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(online.subprocess, "run", fail_check)
    with pytest.raises(subprocess.CalledProcessError):
        online.build(tmp_path / "ISCC.exe", sign_tool=tool, certificate="1" * 40,
                     timestamp="https://tsa.example.org")
    assert len(calls) == 1 and "-CheckStore" in calls[0] and "-ExpectedThumbprint" in calls[0]


def test_failed_signature_preserves_candidate(tmp_path, monkeypatch):
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import online

    signer = tmp_path / "signtool.exe"
    signer.write_bytes(b"synthetic")
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools/online.iss").write_text(f'#define AppVersion "{online.VERSION}"')
    old = tmp_path / "dist/private" / f"PhotoSweep-{online.VERSION}-Windows-x64-Python.exe"
    old.parent.mkdir(parents=True)
    old.write_bytes(b"tested")
    old.with_suffix(".exe.sha256").write_bytes(b"prior checksum")
    monkeypatch.setattr(online, "ROOT", tmp_path)
    monkeypatch.setattr(online, "check_engine", lambda _: None)
    monkeypatch.setattr(online, "inventory", lambda: {"licenses/Inno-Setup.txt": online.ENGINE["license.txt"]})
    monkeypatch.setattr(online, "check_store", lambda *args: None)

    def compile_fixture(command, check):
        stage, = [Path(arg.split("=", 1)[1]) for arg in command if str(arg).startswith("--output-dir=")]
        (stage / old.name).write_bytes(b"rejected")

    def reject(path, *args):
        assert path != old and path.read_bytes() == b"rejected"
        raise ValueError("Untrusted signature")

    monkeypatch.setattr(online.subprocess, "run", compile_fixture)
    monkeypatch.setattr(online, "verify_signature", reject)
    with pytest.raises(ValueError, match="Untrusted"):
        online.build(tmp_path / "ISCC.exe", sign_tool=signer, certificate="2" * 40,
                     timestamp="https://tsa.example.org")
    assert old.read_bytes() == b"tested"
    assert old.with_suffix(".exe.sha256").read_bytes() == b"prior checksum"
    assert not list(old.parent.glob("compile-*"))


def test_release_version_consistency():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]
    for filename, marker in (
        ("src/photosweep/window.py", f'setWindowTitle("PhotoSweep {version}")'),
        ("tools/installer.iss", f'#define AppVersion "{version}"'),
        ("tools/test-installer.ps1", f'$candidate = "{version}"'),
        ("tools/test-online.ps1", f"$version = '{version}'"),
        ("tools/build.ps1", f"PhotoSweep-{version}-Windows-x64-Setup.exe"),
        ("tools/fetch_validation.py", f"PhotoSweep-{version}-Windows-x64-Python.exe"),
        ("tools/scan_installer.py", f"PhotoSweep-{version}-Windows-x64-Python.exe"),
        ("README.md", f"PhotoSweep-{version}-source.zip"),
        ("README.md", f"**{version} candidate"),
        ("RELEASE_NOTES.md", "README.md#optional-tools"),
        ("RELEASE_NOTES.md", f"# PhotoSweep v{version}"),
        ("RELEASE_NOTES.md", f"PhotoSweep-{version}-source.zip.sha256"),
        ("RELEASE.md", f"# PhotoSweep {version}"),
        ("THIRD_PARTY.md", f"# Windows distribution review for {version}"),
        ("CHANGELOG.md", f"## {version} "),
    ):
        assert marker in (ROOT / filename).read_text("utf-8-sig"), filename


def test_public_release_excludes_private_inputs(monkeypatch):
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    from source_release import validate

    for path, data in (
        ("PRIVATE.md", b"personal notes"),
        ("README.md", b"/home/" + b"synthetic/Pictures"),
        ("README.md", b"https://" + b"example:secret@example.invalid/"),
        ("dist/private/PhotoSweep-setup.exe", b"test"),
        ("tools/credentials.py", b"private"),
        (".github/workflows/installer.yml", b"workflow_dispatch:"),
        ("tools/launcher.py", b"MZ\x00binary"),
        ("src/photosweep/layout.onnx", b"unexpected model"),
        ("build/online/checks/validation.zip", b"private"),
    ):
        with pytest.raises(ValueError):
            validate(path, data)
    workflow = (ROOT / ".github/workflows/windows.yml").read_text("utf-8")
    assert "contents: read" in workflow and "python tools/source_release.py" in workflow
    assert "'eng' -notin $langs" in workflow and "Tesseract checksum mismatch" in workflow
    assert "$count -lt 153" in workflow and "SelectNodes('//skipped')" in workflow
    for marker in ("contents: write", "upload-artifact", "fetch_validation", "hosted_validation", "GH_TOKEN"):
        assert marker not in workflow


def test_source_output_protects_linked_files(tmp_path, monkeypatch):
    import pytest

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import source_release as release

    monkeypatch.setattr(release, "source_paths", lambda: [("README.md", b"synthetic")])
    for suffix in (".zip", ".zip.sha256"):
        folder = tmp_path / suffix
        folder.mkdir()
        original = folder / "original.txt"
        original.write_bytes(b"keep")
        link = folder / (release.PREFIX + "-source" + suffix)
        link.hardlink_to(original)
        with pytest.raises(ValueError, match="Unsafe source output"):
            release.build(folder)
        assert original.read_bytes() == link.read_bytes() == b"keep"
        assert len(list(folder.iterdir())) == 2


def test_source_archive_round_trip(tmp_path, monkeypatch):
    from hashlib import sha256
    from zipfile import ZipFile

    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import source_release as release

    files = [("LICENSE", b"license"), ("src/photosweep/window.py", b"synthetic")]
    monkeypatch.setattr(release, "source_paths", lambda: files)
    release.build(tmp_path)
    archive = tmp_path / f"{release.PREFIX}-source.zip"
    data = archive.read_bytes()
    expected = f"{sha256(data).hexdigest()}  {archive.name}\n"
    assert archive.with_suffix(".zip.sha256").read_bytes() == expected.encode("ascii")
    with ZipFile(archive) as z:
        assert [(n, z.read(n)) for n in z.namelist()] == [(f"{release.PREFIX}/{n}", b) for n, b in files]
    release.build(tmp_path)
    assert archive.read_bytes() == data


def test_native_provenance_and_inventory(tmp_path, monkeypatch):
    import pytest
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    from audit_bundle import isolated_search_path, verify_native_inputs

    build = tmp_path / "build"
    table = build / "frozen/PhotoSweep/COLLECT-00.toc"
    output = build / "candidate/PhotoSweep/_internal"
    for path in (table.parent, output, tmp_path / "runtime", tmp_path / "other"):
        path.mkdir(parents=True)
    runtime = tmp_path / "runtime"
    src = runtime / "codec.dll"
    other = tmp_path / "other/codec.dll"
    target = output / "codec.dll"
    for file in (src, other, target):
        file.write_bytes(b"generated")

    def check(source):
        table.write_text(repr(([(target.name, str(source), "BINARY")],)), "utf-8")
        return verify_native_inputs(tmp_path, runtime, runtime)

    monkeypatch.setenv("PATH", str(other.parent))
    monkeypatch.setenv("SystemRoot", str(tmp_path / "windows"))
    assert str(other.parent) not in isolated_search_path(runtime, runtime)
    assert check(src) == 1
    with pytest.raises(ValueError, match="Unapproved native origins"):
        check(other)
    with pytest.raises(ValueError, match="Unapproved native origins"):
        check(runtime / "../other/codec.dll")
    target.write_bytes(b"altered")
    with pytest.raises(ValueError, match="Changed native payload"):
        check(src)
    target.write_bytes(src.read_bytes())
    (output / "extra.pyd").write_bytes(b"unlisted")
    with pytest.raises(ValueError, match="Native inventory"):
        check(src)
