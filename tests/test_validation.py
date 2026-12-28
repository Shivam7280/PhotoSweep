"""Exercise the privacy and integrity gates without touching any real setup files."""

from hashlib import sha256
from io import BytesIO
import json
import lzma
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]


def script(name):
    return runpy.run_path(str(ROOT / "tools" / name))


def test_scan_raw_and_compressed():
    scan = script("scan_installer.py")
    secret = ("ghp_" + "a" * 38).encode("utf-16-le")
    profile = ("Z:" + "/Users/" + "example/test.jpg").encode()
    filters = [{"id": lzma.FILTER_LZMA2, "dict_size": 1 << 15}]
    data = b"MZ" + profile + b"zlb\x1a\x06" + lzma.compress(secret, format=lzma.FORMAT_RAW, filters=filters)
    manifest = {"installer_sha256": sha256(data).hexdigest(), "payload": {"x": sha256(secret).hexdigest()}}
    report = scan["inspect"](data, manifest)
    assert report["findings"]["token"] == report["findings"]["profile"] == 1
    assert "example" not in json.dumps(report)
    with pytest.raises(ValueError, match="Setup hash"):
        scan["inspect"](data + b"edit", manifest)
    manifest["payload"]["extra"] = sha256(b"extra").hexdigest()
    with pytest.raises(ValueError, match="membership"):
        scan["inspect"](data, manifest)
    assert "credentials" in scan["findings"](b"/PASSWORD=synthetic-value", engine=True)
    assert "email" in scan["findings"](b"test@example.invalid")


def test_private_kit_guards(tmp_path, monkeypatch):
    fetch = script("fetch_validation.py")
    unpack = fetch["unpack_verified"]
    base, new = fetch["BASELINE"], fetch["CANDIDATE"]
    previous = fetch["PREVIOUS"]
    pins = {base: sha256(b"old").hexdigest(), previous: sha256(b"previous").hexdigest(), new: sha256(b"new").hexdigest()}
    monkeypatch.setitem(unpack.__globals__, "PINS", pins)

    def bundle(content=b"new", extra=False, old=b"previous"):
        stream = BytesIO()
        with ZipFile(stream, "w") as z:
            z.writestr(base, b"old")
            z.writestr(previous, old)
            z.writestr(new, content)
            z.writestr(fetch["INDEX"], json.dumps({"installer_sha256": pins[new], "signing": "unsigned"}))
            if extra:
                z.writestr("../extra", b"unexpected")
        data = stream.getvalue()
        monkeypatch.setitem(unpack.__globals__, "KIT", sha256(data).hexdigest())
        return data

    with pytest.raises(ValueError, match="integrity"):
        unpack(bundle()[:-1], tmp_path)
    with pytest.raises(ValueError, match="members"):
        unpack(bundle(extra=True), tmp_path)
    with pytest.raises(ValueError, match="SHA-256"):
        unpack(bundle(b"changed"), tmp_path)
    with pytest.raises(ValueError, match="SHA-256"):
        unpack(bundle(old=b"wrong previous"), tmp_path)
    assert not list(tmp_path.iterdir())
    valid = bundle()
    unpack(valid, tmp_path)
    assert (tmp_path / (previous + ".sha256")).read_text().strip() == pins[previous]
    assert (tmp_path / new).read_bytes() == b"new"
    with pytest.raises(FileExistsError):
        unpack(valid, tmp_path)


def test_manual_private_workflow(monkeypatch):
    monkeypatch.setenv("VALIDATION_REPOSITORY", "owner/trial")
    monkeypatch.delenv("CANDIDATE_SHA256", raising=False)
    monkeypatch.delenv("PREVIOUS_SHA256", raising=False)
    monkeypatch.delenv("KIT_SHA256", raising=False)
    fetch = script("fetch_validation.py")
    assert fetch["PINS"] == script("scan_installer.py")["PINS"]
    assert fetch["PREVIOUS"].endswith("PhotoSweep-0.8.5-Windows-x64-Python.exe")
    wf = (ROOT / "tools/installer-validation.yml").read_text("utf-8-sig")
    for expected in ("workflow_dispatch:", "github.event.repository.private == true", "github.repository == vars.VALIDATION_REPOSITORY",
                     "inputs.free_only", "windows-2025", "timeout-minutes: 15", "permissions: {}", "contents: write",
                     "persist-credentials: false", "github.run_attempt == 1"):
        assert expected in wf
    for forbidden in ("push:", "pull_request", "upload-artifact", "cache:", "actions: write"):
        assert forbidden not in wf
    host = (ROOT / "tools/hosted_validation.ps1").read_text("utf-8-sig")
    assert "vars.PREVIOUS_SHA256" in wf and "'Fresh','Upgrade085','Upgrade','Chain085'" in host
    assert "-Credential $login -LoadUserProfile" in host and "Register-ScheduledTask" not in host
    assert "S-1-5-32-544" in host and "S-1-5-32-545" in host
    process = (ROOT / "tools/test-online.ps1").read_text()
    assert "($withPython + $dir) -Refusal 'preserved_directory'" in process
    assert "duration_ms=$timer.ElapsedMilliseconds" in process and "started_utc=$started" in process
    assert "TotalSeconds -gt 60" in host and "TotalMinutes -ge 13" in host
    monkeypatch.setenv("ASSET_ID", "123")
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/public")
    with pytest.raises(ValueError, match="repository"):
        fetch["main"]()
    monkeypatch.setenv("GITHUB_REPOSITORY", fetch["REPO"])
    monkeypatch.setenv("ASSET_ID", "../invalid")
    with pytest.raises(ValueError, match="asset"):
        fetch["main"]()
    monkeypatch.setenv("ASSET_ID", "123")
    with pytest.raises(ValueError, match="pins"):
        fetch["main"]()
    with pytest.raises(ValueError, match="CANDIDATE_SHA256"):
        script("scan_installer.py")["main"]()


def test_standard_account_guard_and_startup_log(tmp_path):
    pwsh = shutil.which("pwsh")
    if not pwsh or sys.platform != "win32":
        pytest.skip("Windows PowerShell 7 required")
    tools = tmp_path / "tools"
    tools.mkdir()
    wrapper = tools / "hosted_validation.ps1"
    shutil.copyfile(ROOT / "tools" / wrapper.name, wrapper)
    command = [pwsh, "-NoProfile", "-NonInteractive", "-File", str(wrapper), "-Python", "unused"]
    # A null SID cannot be the current Windows account. Stop before making any system changes.
    result = subprocess.run([*command, "-ExpectedSid", "S-1-0-0"], capture_output=True, timeout=20)
    assert result.returncode == 1
    log = (tmp_path / "trial.log").read_text("utf-8-sig")
    assert "Checking standard account token" in log
    assert "Expected an isolated local standard user" in log
    assert "Finished all four trials" not in log
    assert not (tmp_path / "runtime").exists()


@pytest.mark.parametrize(("arguments", "message"), [
    (["-Mode", "Upgrade085"], "Only Upgrade085"),
    (["-Mode", "Chain085"], "Only Upgrade085"),
    (["-Mode", "chain085", "-Baseline085SHA256", "a" * 64, "-EmptyPython", "empty"], "Legacy upgrades use"),
    (["-Mode", "Fresh", "-Baseline085SHA256", "b" * 64], "Only Upgrade085"),
    (["-Mode", "Upgrade084"], "Only Upgrade084"),
    (["-Mode", "Chain084"], "Only Upgrade084"),
    (["-Mode", "chain084", "-Baseline084SHA256", "a" * 64, "-EmptyPython", "empty"], "Legacy upgrades use"),
    (["-Mode", "Fresh", "-Baseline084SHA256", "b" * 64], "Only Upgrade084"),
    (["-Mode", "Upgrade083"], "Only Upgrade083"),
    (["-Mode", "Chain083"], "Only Upgrade083"),
    (["-Mode", "Fresh", "-Baseline083SHA256", "b" * 64], "Only Upgrade083"),
    (["-Mode", "Upgrade082"], "Only Upgrade082"),
    (["-Mode", "Chain082"], "Only Upgrade082"),
    (["-Mode", "Fresh", "-Baseline082SHA256", "b" * 64], "Only Upgrade082"),
    (["-Mode", "Upgrade081"], "Only Upgrade081"),
    (["-Mode", "Chain081"], "Only Upgrade081"),
    (["-Mode", "Fresh", "-PreviousSHA256", "a" * 64], "Only Upgrade081"),
    (["-Mode", "Upgrade", "-EmptyPython", "empty"], "Legacy upgrades use"),
])
def test_installer_trial_rejects_unsafe_combinations(tmp_path, arguments, message):
    pwsh = shutil.which("pwsh")
    if not pwsh or sys.platform != "win32":
        pytest.skip("Windows PowerShell 7 required")
    # The isolated copy has no executable or inventory. Reject the arguments before
    # accessing the Windows installation or creating any test state.
    tools = tmp_path / "tools"
    tools.mkdir()
    script_path = tools / "test-online.ps1"
    shutil.copyfile(ROOT / "tools" / script_path.name, script_path)
    result = subprocess.run(
        [pwsh, "-NoProfile", "-NonInteractive", "-File", str(script_path), *arguments],
        cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
    )
    assert result.returncode != 0
    assert message in result.stderr
    assert list(tmp_path.iterdir()) == [tools]


def test_upgrade_missing_runtime_preserves_existing_installation(tmp_path):
    check_upgrade = script("preflight.py")["check_upgrade"]
    app = tmp_path / "synthetic installation"
    app.mkdir()
    files = {"unins000.exe": b"program", "unins000.dat": b"log", "launcher.py": b"test"}
    for name, content in files.items():
        (app / name).write_bytes(content)
    manifest = sha256(files["launcher.py"]).hexdigest() + "  launcher.py"
    with pytest.raises(ValueError, match="Missing previous runtime"):
        check_upgrade(app, manifest)
    assert {file.name: file.read_bytes() for file in app.iterdir()} == files


@pytest.mark.parametrize("version", ["0.8.1", "0.8.2", "0.8.3", "0.8.4", "0.8.5"])
@pytest.mark.parametrize("legacy", [False, True])
def test_upgrade_layout_checks_are_read_only(tmp_path, monkeypatch, legacy, version):
    check = script("preflight.py")["check_upgrade"]
    monkeypatch.setitem(check.__globals__, "__file__", str(tmp_path / "preflight.py"))
    root = tmp_path / "App"
    (root / "notices").mkdir(parents=True)
    notice = "notices/Inno-Setup.txt"
    for name in ("launcher.py", notice, "unins000.exe", "unins000.dat", "unrelated.txt"):
        (root / name).write_bytes(b"original")
    digest = sha256(b"original").hexdigest()
    manifest = f"{digest}  launcher.py\n{digest}  {notice}"
    guide = root / "MIGRATION.md"
    if version in {"0.8.4", "0.8.5"}:
        guide.write_bytes(b"original")
        manifest += f"\n{digest}  MIGRATION.md"
    args = {"version": version, "installed_runtime": legacy}
    if legacy:
        (tmp_path / "upgrade-080.txt").write_text(f"{digest}  provision.py\n{digest}  windows-runtime.txt")
        legacy_file = tmp_path / "upgrade-080.txt"
        monkeypatch.setitem(check.__globals__["BASELINES"], "0.8.0",
                            (legacy_file.name, sha256(legacy_file.read_bytes()).hexdigest()))
        with pytest.raises(ValueError, match="Missing previous runtime"):
            check(root, manifest, **args)
        (root / "runtime").mkdir()
        for name in ("provision.py", "windows-runtime.txt"):
            with pytest.raises(FileNotFoundError):
                check(root, manifest, **args)
            (root / name).write_bytes(b"original")
        (root / "provision.py").write_bytes(b"edited")
        with pytest.raises(ValueError, match="Changed"):
            check(root, manifest, **args)
        (root / "provision.py").write_bytes(b"original")
    check(root, manifest, **args)
    if version in {"0.8.4", "0.8.5"}:
        guide.write_bytes(b"edited")
        with pytest.raises(ValueError, match="Changed"):
            check(root, manifest, **args)
        assert guide.read_bytes() == b"edited"
        guide.write_bytes(b"original")
    else:
        guide.write_bytes(b"original")
        with pytest.raises(ValueError, match="migration guide conflict"):
            check(root, manifest, **args)
        assert guide.read_bytes() == b"original"
        guide.rename(root / "prior-guide.md")
    with pytest.raises(ValueError, match="Unknown upgrade"):
        check(root, manifest, version="0.8.6", installed_runtime=legacy)
    (root / notice).write_bytes(b"edited")
    with pytest.raises(ValueError, match="Changed"):
        check(root, manifest, **args)
    assert (root / notice).read_bytes() == b"edited"
    (root / notice).write_bytes(b"original")
    assert all(p.read_bytes() == b"original" for p in root.rglob("*") if p.is_file())


@pytest.mark.parametrize("unexpected", ["runtime", "provision.py", "windows-runtime.txt"])
@pytest.mark.parametrize("version", ["0.8.1", "0.8.2", "0.8.3", "0.8.4", "0.8.5"])
def test_rejects_mixed_runtime(tmp_path, unexpected, version):
    check = script("preflight.py")["check_upgrade"]
    for name in ("unins000.exe", "unins000.dat", unexpected):
        (tmp_path / name).write_bytes(b"preserve")
    manifest = ""
    if version in {"0.8.4", "0.8.5"}:
        (tmp_path / "MIGRATION.md").write_bytes(b"guide")
        manifest = sha256(b"guide").hexdigest() + "  MIGRATION.md"
    with pytest.raises(ValueError, match="Mixed runtime"):
        check(tmp_path, manifest, version=version, installed_runtime=False)
    assert (tmp_path / unexpected).read_bytes() == b"preserve"


@pytest.mark.parametrize("version", ["0.8.0", "0.8.1", "0.8.2", "0.8.3", "0.8.4", "0.8.5"])
def test_setup_requires_the_complete_reviewed_manifest(version, tmp_path, monkeypatch):
    load = script("preflight.py")["load_manifest"]
    # Inno extracts private copies. Sync clients may add hard links to the
    # checkout while tests run. Never change the files in that checkout.
    file = tmp_path / load.__globals__["BASELINES"][version][0]
    source = ROOT / "tools" / file.name
    load.__globals__["check_path"](source)
    shutil.copyfile(source, file)
    monkeypatch.setitem(load.__globals__, "__file__", str(tmp_path / "preflight.py"))
    original = load(version)
    assert "  launcher.py" in original
    alias = tmp_path / "second-link"
    alias.hardlink_to(file)
    with pytest.raises(ValueError, match="Unexpected file type"):
        load(version)
    assert alias.read_bytes() == original.encode("ascii")
    file.rename(tmp_path / "linked-manifest")
    for invalid in (b"", original.splitlines()[0].encode("ascii"), b"changed"):
        file.write_bytes(invalid)
        with pytest.raises(ValueError, match="Unexpected upgrade manifest"):
            load(version)


@pytest.mark.parametrize("version", ["0.8.4", "0.8.5"])
def test_requires_an_owned_unlinked_guide(tmp_path, version):
    check = script("preflight.py")["check_upgrade"]
    args = {"version": version, "installed_runtime": False}
    for name in ("unins000.exe", "unins000.dat"):
        (tmp_path / name).write_bytes(b"setup")
    guide = tmp_path / "MIGRATION.md"
    with pytest.raises(ValueError, match="Missing migration guide entry"):
        check(tmp_path, "", **args)
    manifest = sha256(b"guide").hexdigest() + "  MIGRATION.md"
    with pytest.raises(FileNotFoundError):
        check(tmp_path, manifest, **args)
    assert not guide.exists()
    outside = tmp_path / "user-copy.md"
    outside.write_bytes(b"guide")
    guide.hardlink_to(outside)
    before = outside.stat().st_mtime_ns
    with pytest.raises(ValueError, match="Unexpected file type"):
        check(tmp_path, manifest, **args)
    assert outside.read_bytes() == guide.read_bytes() == b"guide"
    assert outside.stat().st_mtime_ns == before
