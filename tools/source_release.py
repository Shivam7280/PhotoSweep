"""Create a deterministic source-only release, never an upload."""

import hashlib
import re
import subprocess
import tomllib
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]
PREFIX = f"PhotoSweep-{VERSION}"
MODEL = "fcaa666d2b3ac84acd0d72ce84814d0a1fcc7b4de43ca255e522953a57fa9fac"
ALLOWED = re.compile(
    r"(?:[A-Z_]+\.md|LICENSE|\.gitignore|\.gitattributes|pyproject\.toml|licenses/(?:L?GPL-[0-9.]+|Inno-Setup)\.txt"
    r"|src/photosweep/(?:[a-z_]+\.py|layout\.onnx)|tests/test_[a-z_]+\.py"
    r"|tools/(?:installer-validation\.yml|(?:audit_bundle|benchmark|fetch_validation|freeze|launcher|online|"
    r"preflight|scan_installer|source_release|train_classifier|wheel_audit)\.py|test-(?:installer|online)\.ps1|"
    r"(?:build|verify-signature|hosted_validation)\.ps1|(?:installer|online)\.iss|"
    r"upgrade-080\.txt|windows-runtime\.txt|release-requirements\.txt)"
    r"|\.github/(?:workflows/windows\.yml|ISSUE_TEMPLATE/(?:bug|feature)\.md|PULL_REQUEST_TEMPLATE\.md))"
)


def validate(name, data):
    if not ALLOWED.fullmatch(name) or len(data) > 2_000_000:
        raise ValueError(f"Review unexpected source file: {name}")
    if name.endswith(".onnx"):
        if hashlib.sha256(data).hexdigest() != MODEL:
            raise ValueError("Unreviewed classifier")
        return
    if b"\x00" in data:
        raise ValueError(f"Binary content in {name}")
    text = data.decode("utf-8-sig")
    for path in (ROOT, Path.home()):
        if len(path.parts) > 1 and any(s.casefold() in text.casefold()
                                       for s in (str(path), path.as_posix())):
            raise ValueError(f"Local path in {name}")
    if re.search(r"(?i)(?:[a-z]:[\\/]users[\\/]|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
                 r"github_pat_[a-z0-9_]{30,}|gh[pousr]_[a-z0-9]{30,})", text):
        raise ValueError(f"Review possible private data in {name}")


def source_paths():
    raw = subprocess.check_output(["git", "ls-tree", "-rz", "HEAD"], cwd=ROOT)
    blobs = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        meta, name = entry.decode("utf-8").split("\t", 1)
        mode, kind, oid = meta.split()
        if mode not in {"100644", "100755"} or kind != "blob" or name in blobs:
            raise ValueError(f"Unexpected source entry: {name}")
        blobs[name] = oid
    names = sorted(blobs)
    required = {"LICENSE", "README.md", "pyproject.toml", "src/photosweep/layout.onnx",
                "tools/train_classifier.py", "THIRD_PARTY.md", "RELEASE_NOTES.md"}
    if not required.issubset(names):
        raise ValueError(f"Missing files: {sorted(required.difference(names))}")
    for name in names:
        data = subprocess.check_output(["git", "cat-file", "blob", blobs[name]], cwd=ROOT)
        if name == "pyproject.toml" and tomllib.loads(data.decode())["project"]["version"] != VERSION:
            raise ValueError("Commit the version change before packaging")
        validate(name, data)
        yield name, data


def build(output):
    files = list(source_paths())
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"{PREFIX}-source.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        for name, data in files:
            item = zipfile.ZipInfo(str(PurePosixPath(PREFIX, name)))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            bundle.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() or len(bundle.namelist()) != len(files):
            raise ValueError("Source archive verification failed")
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    (output / (archive.name + ".sha256")).write_text(
        f"{checksum}  {archive.name}\n", encoding="ascii", newline="\n")
    print(f"{len(files)} allowed file paths | {archive.name} | {checksum}")


if __name__ == "__main__":
    build(ROOT / "dist" / "public-source")
