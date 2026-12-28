"""Record actual shipped files, codec imports and the evidence behind the binary hold."""

import ast
import hashlib
import json
import os
import sys
from pathlib import Path

def isolated_search_path(prefix, base):
    """Do not inherit DLL search paths from unrelated desktop applications."""
    return os.pathsep.join(str(p) for p in (
        Path(prefix) / "Scripts", Path(base), Path(base) / "DLLs",
        Path(prefix) / "Lib/site-packages/PySide6",
        Path(os.environ["SystemRoot"]) / "System32", Path(os.environ["SystemRoot"]),
    ))


def verify_native_inputs(root, prefix=sys.prefix, base=sys.base_prefix):
    """Check collected native files against their recorded, approved origins.

    Run before the frozen self-test and again before signing. This covers
    PyInstaller's internal payload. OCR has a separate SHA-256 manifest.
    """
    root = Path(root).resolve(strict=True)
    output = root / "build/candidate/PhotoSweep/_internal"
    table = root / "build/frozen/PhotoSweep/COLLECT-00.toc"
    if output.resolve(strict=True) != output or table.resolve(strict=True) != table:
        raise ValueError("Linked build inputs")
    rows, = ast.literal_eval(table.read_text("utf-8"))
    allowed = (Path(prefix).resolve(strict=True), Path(base).resolve(strict=True))
    seen = set()
    rejected = []
    suffixes = {".exe", ".dll", ".pyd"}
    for name, raw, _ in rows:
        relative = Path(name)
        if relative.suffix.lower() not in suffixes or relative == Path("PhotoSweep.exe"):
            continue
        if relative.anchor or ".." in relative.parts or relative in seen:
            raise ValueError("Unexpected collection entry")
        seen.add(relative)
        source = Path(raw)
        target = output / relative
        if (not source.is_absolute() or not any(source.is_relative_to(p) for p in allowed)
                or source.resolve(strict=True) != source or target.resolve(strict=True) != target):
            rejected.append(relative.name)
            continue
        with source.open("rb") as original, target.open("rb") as frozen:
            if hashlib.file_digest(original, "sha256").digest() != hashlib.file_digest(frozen, "sha256").digest():
                raise ValueError(f"Changed native payload: {relative.name}")
    if rejected:
        raise ValueError(f"Unapproved native origins ({len(rejected)}): {', '.join(sorted(rejected)[:5])}")
    actual = {f.relative_to(output) for f in output.rglob("*") if f.suffix.lower() in suffixes}
    if not seen or actual != seen:
        raise ValueError("Native inventory does not match PyInstaller's collection table")
    return len(seen)


def inspect_bundle(root):
    import pefile

    root = Path(root)
    files = []
    for path in sorted(root.rglob("*")):
        if path.is_file():
            with path.open("rb") as stream:
                checksum = hashlib.file_digest(stream, "sha256").hexdigest()
            files.append({"file": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
                          "sha256": checksum})
    codec, = (root / "_internal/av.libs").glob("avcodec-*.dll")
    with pefile.PE(str(codec), fast_load=True) as pe:
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
        imports = sorted(m.dll.decode("ascii") for m in pe.DIRECTORY_ENTRY_IMPORT)
    notices = root / "notices"
    packages = (notices / "components.txt").read_text(encoding="utf-8").splitlines()
    missing = [line.split()[0] for line in packages[1:]
               if not list(notices.glob(line.split()[0] + "-*.txt"))]
    if missing:
        raise ValueError(f"Package notices missing for {missing}")
    return {"scope": "Frozen application before installer-only additions",
            "binary_distribution": "hold pending corresponding source and native license review",
            "components": packages, "ffmpeg_codec_imports": imports, "files": files}


if __name__ == "__main__":
    report = inspect_bundle(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(len(report["files"]), "files inventoried")
    print([s for s in report["ffmpeg_codec_imports"] if "x26" in s])
