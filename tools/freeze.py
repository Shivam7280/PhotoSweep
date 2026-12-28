"""Create an unpacked Windows release with package notices."""

import os
import json
import hashlib
import shutil
import sys
from importlib import metadata
from pathlib import Path

from audit_bundle import isolated_search_path, verify_native_inputs

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
if sys.platform != "win32" or sys.version_info[:2] != (3, 12):
    raise SystemExit("Build with Python 3.12 on Windows.")

os.environ["PATH"] = isolated_search_path(sys.prefix, sys.base_prefix)
import PyInstaller.__main__

PyInstaller.__main__.run([
    "--onedir", "--windowed", "--noupx", "--name", "PhotoSweep",
    "--paths", "src", "--specpath", "build", "--workpath", "build/frozen",
    "--distpath", "build/candidate", "--add-data", str(ROOT / "src/photosweep/layout.onnx") + ";photosweep",
    "--exclude-module", "onnx", "--exclude-module", "pytest",
    "--exclude-module", "tkinter", "--exclude-module", "matplotlib",
    "--hidden-import", "PySide6.QtSvg", "--hidden-import", "scipy.fftpack",
    "--collect-all", "tzdata", "--collect-all", "av", "--collect-binaries", "onnxruntime",
    "tools/launcher.py",
])

verify_native_inputs(ROOT)
out = ROOT / "build/candidate/PhotoSweep"
shutil.copyfile("LICENSE", out / "LICENSE.txt")
notices = out / "notices"
notices.mkdir(exist_ok=True)
shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", notices / "Python.txt")
packages = ("av ImageHash numpy onnxruntime opencv-python-headless pillow PySide6 "
            "PySide6_Essentials PySide6_Addons PyWavelets scipy shiboken6 "
            "pyinstaller packaging protobuf flatbuffers psutil tzdata").split()
with (notices / "components.txt").open("w", encoding="utf-8") as listing:
    listing.write(f"Python {sys.version}\n")
    for package in packages:
        dist = metadata.distribution(package)
        listing.write(f"{dist.name} {dist.version}\n")
        for i, path in enumerate(dist.files or []):
            if any(word in path.name.lower() for word in ("license", "copying", "notice")):
                source = Path(dist.locate_file(path))
                if source.is_file() and source.suffix.lower() not in {".py", ".pyc"}:
                    shutil.copyfile(source, notices / f"{package}-{i}-{source.name}.txt")


# Bundle a separately reviewed Tesseract distribution from private staging.
# The manifest is never read from the repository or copied to public CI.
ocr = Path(os.environ["PHOTOSWEEP_OCR"])
files = json.loads(Path(os.environ["PHOTOSWEEP_OCR_MANIFEST"]).read_text("utf-8"))
if not {"tesseract.exe", "tessdata/eng.traineddata"}.issubset(files):
    raise ValueError("English OCR inputs missing")
for name, expected in files.items():
    if name not in {"tesseract.exe", "tessdata/eng.traineddata"} and not (
            Path(name).name == name and name.lower().endswith(".dll") and ":" not in name):
        raise ValueError("Unexpected OCR file")
    source = ocr / name
    if source.resolve() != source or source.stat().st_nlink != 1:
        raise ValueError("Linked OCR input")
    dest = out / "ocr" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as output:
        output.write(source.read_bytes())
    if hashlib.sha256(dest.read_bytes()).hexdigest() != expected:
        raise ValueError("Unexpected OCR checksum")
(notices / "ocr-components.json").write_text(json.dumps(files, indent=2), encoding="ascii")
for name in ("MIGRATION.md", "PRIVACY.md"):
    shutil.copyfile(ROOT / name, out / name)
