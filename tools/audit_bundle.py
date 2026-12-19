"""Record actual shipped files, codec imports and the evidence behind the binary hold."""

import hashlib
import json
import sys
from pathlib import Path

import pefile


def inspect_bundle(root):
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
