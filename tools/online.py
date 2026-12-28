"""Build the private application-only Windows setup."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from source_release import ROOT, VERSION, validate

MODULES = """__init__ __main__ analysis content detection export export_view features history
image_review library metadata review scanner takeout theme timeline timeline_view window""".split()
RUNTIME = """av flatbuffers imagehash numpy onnxruntime opencv-python-headless packaging
pillow protobuf pyside6-essentials pywavelets scipy shiboken6""".split()


def check_lock(text):
    pins = dict(line.split("==") for line in (ROOT / "tools/release-requirements.txt").read_text().splitlines())
    pins = {name.lower().replace("_", "-"): version for name, version in pins.items()}
    pending = set(RUNTIME)
    for line in text.splitlines():
        match = re.fullmatch(
            r"([\w-]+) @ https://files\.pythonhosted\.org/packages/[a-f0-9]{2}/[a-f0-9]{2}/"
            r"[a-f0-9]{60}/([\w]+)-([\d.]+)-[\w.]+-[\w.]+-(?:win_amd64|any)\.whl "
            r"--hash=sha256:[a-f0-9]{64}", line)
        if not match:
            raise ValueError("Invalid Windows wheel reference")
        name, wheel, version = match.groups()
        key = name.lower().replace("_", "-")
        if key not in pending or wheel.lower().replace("_", "-") != key or pins[key] != version:
            raise ValueError(f"Unexpected wheel for {name}")
        pending.remove(key)
    if pending:
        raise ValueError(f"Missing wheels for {sorted(pending)}")


SETUP_ONLY = (
    "tools/preflight.py", "tools/upgrade-080.txt", "tools/upgrade-081.txt",
    "tools/upgrade-082.txt", "tools/upgrade-083.txt", "tools/upgrade-084.txt", "tools/upgrade-085.txt",
)


def inventory():
    paths = [f"src/photosweep/{name}.py" for name in MODULES] + [
        "src/photosweep/layout.onnx", "tools/launcher.py", *SETUP_ONLY,
        "licenses/Inno-Setup.txt", "tools/train_classifier.py", "LICENSE",
        "README.md", "MIGRATION.md", "THIRD_PARTY.md", "SECURITY.md", "pyproject.toml",
        "licenses/GPL-2.0.txt", "licenses/LGPL-2.1.txt", "licenses/LGPL-3.0.txt",
    ]
    entries = {}
    for name in paths:
        path = ROOT / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(name)
        data = path.read_bytes()
        validate(name, data)
        digest = hashlib.sha256(data).hexdigest()
        entries[name] = digest
    return entries


ENGINE = {
    "ISCC.exe": "e0f9f1dc32032650c6629f6dee41eb6d20ba140e4e3c07c25d8a24f9ba781644",
    "ISCmplr.dll": "7bf5943088e20ab95863a640d99c0234cf98e57850af82cdb465589f994d87de",
    "ISPP.dll": "fef3c09323ffbcead73c306aa2626fc7dd1e316bf1a55d541d925286e5366015",
    "ISPPBuiltins.iss": "cf7e509e2f0356b06f302d0e748bc8694a20114e5c00d7a0654183d5fe7f15a7",
    "Default.isl": "f2bbf8236200fd41919ac9cfde05841066ae4194deb36d06dc9445fdef99883b",
    "Setup.e32": "0bddcbb0d3a739a54a9e89341b4543b2df8c01ce3f93e76f6adf2388b1c59468",
    "Setup.e64": "db68b336a2fdebd91850880ab51d7dd3b7a2e9e161be19e8f568a6802ad43a73",
    "SetupLdr.e32": "3c6c29ff87a2f3bcc0f9d36a3465f39de4cdc7fbb8086b7a053c5f6d84f709f8",
    "SetupLdr.e64": "9d58cb13add71e36c2057ab49549c5d1ad5005495cac93d2eb951c5d3004c9da",
    "islzma-x64.dll": "40ff69ac37464035cec3338637f360f035f69beff8263c47f5913cbac8813158",
    "license.txt": "2e5346868c2a18434489824e11d65c3031620f792fefc415d05f19cd441abf5c",
}


def check_engine(compiler):
    directory = Path(compiler).parent
    if Path(compiler).name.lower() != "iscc.exe":
        raise ValueError("Expected the reviewed Inno Setup compiler")
    for name, expected in ENGINE.items():
        source = directory / name
        if source.resolve() != source or hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Review changed Inno Setup component {name}")


PROFILE = ROOT / "build/signing-review/current-user.json"


def store_settings(profile):
    """Load only public settings. No automatic certificate selection."""
    data = json.loads(profile.read_text("utf-8-sig"))
    if (not isinstance(data, dict) or set(data) != {"store", "sign_tool", "certificate", "timestamp"}
            or data["store"] != "CurrentUser/My"):
        raise ValueError("Expected a CurrentUser/My profile with only the documented fields")
    if not isinstance(data["sign_tool"], str) or not data["sign_tool"]:
        raise ValueError("Missing SignTool path")
    tool = (ROOT / data["sign_tool"]).resolve(strict=True)
    cert, url = data["certificate"], data["timestamp"]
    if cert is not None and (not isinstance(cert, str) or not re.fullmatch("[a-fA-F0-9]{40}", cert)):
        raise ValueError("Invalid thumbprint in local profile")
    if url is not None:
        validate_timestamp(url)
    return tool, cert, url


def validate_timestamp(url):
    if not isinstance(url, str) or not re.fullmatch(
            r"https://[a-zA-Z0-9.-]+(?::[0-9]+)?(?:/[a-zA-Z0-9_./-]*)?", url):
        raise ValueError("Provide a trusted HTTPS RFC 3161 endpoint without query parameters")
    parsed = urlsplit(url)
    if parsed.port == 0 or any(not part or part.startswith("-") or part.endswith("-")
                               for part in parsed.hostname.split(".")):
        raise ValueError("Invalid timestamp host or port")


def check_store(tool, thumbprint):
    command = ["pwsh.exe", "-NoProfile", "-NonInteractive", "-File",
               str(ROOT / "tools/verify-signature.ps1"), "-CheckStore", "-SignTool", str(tool)]
    if thumbprint:
        command.extend(["-ExpectedThumbprint", thumbprint])
    subprocess.run(command, check=True)


def signing_options(tool, thumbprint, timestamp):
    """Only explicit local-store signing. No command fragments or key files."""
    if not any(value is not None for value in (tool, thumbprint, timestamp)):
        return []
    if not tool or not re.fullmatch(r"[0-9a-fA-F]{40}", thumbprint or ""):
        raise ValueError("Signing requires SignTool and an approved certificate thumbprint")
    validate_timestamp(timestamp)
    tool = Path(tool).resolve(strict=True)
    if tool.name.lower() != "signtool.exe" or any(c in str(tool) for c in '"$\r\n'):
        raise ValueError("Invalid SignTool path")
    return ["--define=PhotoSweepSign",
            f"--signtool=PhotoSweepStore=$q{tool}$q sign /s My /sha1 {thumbprint} "
            f"/fd SHA256 /tr {timestamp} /td SHA256 $f"]


def verify_signature(path, tool, thumbprint):
    subprocess.run(["pwsh.exe", "-NoProfile", "-NonInteractive", "-File",
                    str(ROOT / "tools/verify-signature.ps1"), "-Path", str(path),
                    "-SignTool", str(tool), "-ExpectedThumbprint", thumbprint], check=True)


def build(compiler, *, sign_tool=None, certificate=None, timestamp=None):
    check_engine(compiler)
    if sign_tool is not None:
        sign_tool = Path(sign_tool).resolve(strict=True)
    options = signing_options(sign_tool, certificate, timestamp)
    if options:
        check_store(sign_tool, certificate)
    entries = inventory()
    if entries["licenses/Inno-Setup.txt"] != ENGINE["license.txt"]:
        raise ValueError("Inno Setup notice changed")
    work = ROOT / "build/online"
    work.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in entries:
        if name in SETUP_ONLY:
            continue
        dest = r"{app}\photosweep" if name.startswith("src/") else "{app}"
        if name.startswith("licenses/"):
            dest = r"{app}\notices"
        lines.append(f'Source: "{ROOT / name}"; DestDir: "{dest}"; Flags: ignoreversion')
    (work / "payload.iss").write_text("\n".join(lines), encoding="utf-8-sig")
    definition = (ROOT / "tools/online.iss").read_text(encoding="utf-8-sig")
    if f'#define AppVersion "{VERSION}"' not in definition:
        raise ValueError("Installer version differs from project version")
    setup = ROOT / f"dist/private/PhotoSweep-{VERSION}-Windows-x64-Python.exe"
    # Keep an already tested installer intact if compilation or trust checks fail.
    setup.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="compile-", dir=setup.parent) as stage:
        subprocess.run([compiler, "--quiet", "--no-ide-signtools", f"--output-dir={stage}",
                        *options, str(ROOT / "tools/online.iss")], check=True)
        candidate = Path(stage) / setup.name
        if not candidate.is_file() or inventory() != entries:
            raise ValueError("Missing installer or inputs changed during compilation")
        if options:
            verify_signature(candidate, sign_tool, certificate)
        digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
        candidate.replace(setup)
    setup.with_suffix(".exe.sha256").write_text(f"{digest}  {setup.name}\n", encoding="ascii")
    report = {"signing": "store" if options else "unsigned", "engine": ENGINE,
              "status": "private, validation pending", "installer_sha256": digest,
              "payload": entries, "compiler_sha256": hashlib.sha256(Path(compiler).read_bytes()).hexdigest()}
    (work / "inventory.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(setup.name, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, nargs="?")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--check-signing", action="store_true", help="Read-only store profile check")
    actions.add_argument("--sign-with-store", action="store_true", help="Sign using the private build profile")
    parser.add_argument("--sign-tool", type=Path, help="Microsoft SDK SignTool. Omit for private unsigned builds.")
    parser.add_argument("--certificate", help="CurrentUser/My certificate thumbprint")
    parser.add_argument("--timestamp", help="HTTPS RFC 3161 endpoint")
    args = parser.parse_args()
    try:
        tool, cert, url = args.sign_tool, args.certificate, args.timestamp
        if args.sign_with_store or args.check_signing:
            if any(v is not None for v in (tool, cert, url)):
                parser.error("Do not mix the store profile and individual signing arguments")
            tool, cert, url = store_settings(PROFILE)
        if args.check_signing:
            if not url:
                print("The approved timestamp endpoint is pending.", flush=True)
            check_store(tool, cert)
            signing_options(tool, cert, url)
            print("Local signer preflight passed. No executable was signed.")
        else:
            if args.compiler is None:
                parser.error("Provide the Inno compiler path")
            build(args.compiler.resolve(strict=True), sign_tool=tool, certificate=cert, timestamp=url)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    except subprocess.CalledProcessError:
        parser.exit(1, "Signing check or compiler failed. No candidate was promoted.\n")
