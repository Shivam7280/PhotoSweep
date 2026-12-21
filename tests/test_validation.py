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
    pins = {base: sha256(b"old").hexdigest(), new: sha256(b"new").hexdigest()}
    monkeypatch.setitem(unpack.__globals__, "PINS", pins)

    def bundle(content=b"new", extra=False):
        stream = BytesIO()
        with ZipFile(stream, "w") as z:
            z.writestr(base, b"old")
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
    assert not list(tmp_path.iterdir())
    valid = bundle()
    unpack(valid, tmp_path)
    assert (tmp_path / new).read_bytes() == b"new"
    with pytest.raises(FileExistsError):
        unpack(valid, tmp_path)


def test_manual_private_workflow(monkeypatch):
    monkeypatch.setenv("VALIDATION_REPOSITORY", "owner/trial")
    monkeypatch.delenv("CANDIDATE_SHA256", raising=False)
    monkeypatch.delenv("KIT_SHA256", raising=False)
    fetch = script("fetch_validation.py")
    assert fetch["PINS"] == script("scan_installer.py")["PINS"]
    wf = (ROOT / "tools/installer-validation.yml").read_text("utf-8-sig")
    for expected in ("workflow_dispatch:", "github.event.repository.private == true", "github.repository == vars.VALIDATION_REPOSITORY",
                     "inputs.free_only", "windows-2025", "timeout-minutes: 15", "permissions: {}", "contents: write",
                     "persist-credentials: false", "github.run_attempt == 1"):
        assert expected in wf
    for forbidden in ("push:", "pull_request", "upload-artifact", "cache:", "actions: write"):
        assert forbidden not in wf
    host = (ROOT / "tools/hosted_validation.ps1").read_text("utf-8-sig")
    assert "-Credential $login -LoadUserProfile" in host and "Register-ScheduledTask" not in host
    assert "S-1-5-32-544" in host and "S-1-5-32-545" in host
    process = (ROOT / "tools/test-online.ps1").read_text()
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
    assert "Finished both trials" not in log
    assert not (tmp_path / "runtime").exists()
