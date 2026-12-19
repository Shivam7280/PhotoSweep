"""Build the private application-only Windows setup."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from source_release import ROOT, VERSION, validate

MODULES = """__init__ __main__ analysis content detection export export_view features history
image_review library metadata review scanner takeout theme timeline timeline_view window""".split()
RUNTIME = """av flatbuffers imagehash numpy onnxruntime opencv-python-headless packaging
pillow protobuf pyside6-essentials pywavelets scipy shiboken6""".split()
MODEL = "fcaa666d2b3ac84acd0d72ce84814d0a1fcc7b4de43ca255e522953a57fa9fac"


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


def inventory():
    paths = [f"src/photosweep/{name}.py" for name in MODULES] + [
        "src/photosweep/layout.onnx", "tools/launcher.py", "tools/preflight.py", "tools/upgrade-080.txt",
        "licenses/Inno-Setup.txt", "tools/train_classifier.py", "LICENSE",
        "README.md", "THIRD_PARTY.md", "SECURITY.md", "pyproject.toml",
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
        if name.endswith(".onnx") and digest != MODEL:
            raise ValueError("Unreviewed classifier")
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


def build(compiler):
    check_engine(compiler)
    entries = inventory()
    if entries["licenses/Inno-Setup.txt"] != ENGINE["license.txt"]:
        raise ValueError("Inno Setup notice changed")
    work = ROOT / "build/online"
    work.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in entries:
        if name in {"tools/preflight.py", "tools/upgrade-080.txt"}:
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
    subprocess.run([compiler, "/Q", str(ROOT / "tools/online.iss")], check=True)
    if not setup.is_file() or inventory() != entries:
        raise ValueError("Missing installer or inputs changed during compilation")
    digest = hashlib.sha256(setup.read_bytes()).hexdigest()
    setup.with_suffix(".exe.sha256").write_text(f"{digest}  {setup.name}\n", encoding="ascii")
    report = {"engine": ENGINE, "status": "private, validation pending", "installer_sha256": digest,
              "payload": entries, "compiler_sha256": hashlib.sha256(Path(compiler).read_bytes()).hexdigest()}
    (work / "inventory.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(setup.name, digest)


if __name__ == "__main__":
    build(str(Path(sys.argv[1]).resolve(strict=True)))
