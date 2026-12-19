"""Inventory the exact upstream wheels, without importing or extracting their code."""

from email.parser import BytesParser
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from online import ROOT, check_lock


def inspect_wheels(directory):
    lock = (ROOT / "tools/windows-runtime.txt").read_text(encoding="ascii")
    check_lock(lock)
    expected = {}
    for line in lock.splitlines():
        package, _, url, digest = line.split()
        expected[url.split("/")[-1]] = (package, digest.split(":")[-1])
    if {p.name for p in directory.glob("*.whl")} != set(expected):
        raise ValueError("Wheel directory must match the Windows lock exactly")
    result = {}
    for name, (package, digest) in expected.items():
        with (directory / name).open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Wheel checksum mismatch for {package}")
            with ZipFile(stream) as wheel:
                meta, = [p for p in wheel.namelist() if p.endswith(".dist-info/METADATA")]
                info = BytesParser().parsebytes(wheel.read(meta))
                native, notices = {}, {}
                for path in wheel.namelist():
                    leaf = path.split("/")[-1].lower()
                    if leaf.endswith((".dll", ".pyd", ".exe")):
                        native[path] = sha256(wheel.read(path)).hexdigest()
                    if leaf.startswith(("license", "copying", "notice", "thirdpartynotice")):
                        notices[path] = sha256(wheel.read(path)).hexdigest()
                if package == "opencv-python-headless":
                    plugin = "cv2/opencv_videoio_ffmpeg510_64.dll"
                    if native.get(plugin) != "939bb62c07dd6884fef14d31bd423aee1be8f6a08cac599593b73540b8e3c326":
                        raise ValueError("OpenCV plugin changed. Recheck NATIVE.md")
                if not notices:
                    raise ValueError(f"Review missing notice for {name}")
                result[package] = {
                    "wheel": name, "sha256": digest, "version": info["Version"],
                    "declared": info.get("License-Expression") or info.get("License"),
                    "native": native, "notices": notices,
                }
    return result


if __name__ == "__main__":
    report = inspect_wheels(Path(sys.argv[1]))
    output = ROOT / "build/online/wheel-audit.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(len(report), "wheels verified,", sum(len(v["native"]) for v in report.values()),
          "native files. License metadata is not redistribution clearance.")
