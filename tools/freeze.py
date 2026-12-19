"""Create an unpacked Windows release with package notices."""

import os
import shutil
import sys
from importlib import metadata
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
if sys.platform != "win32" or sys.version_info[:2] != (3, 12):
    raise SystemExit("Build with Python 3.12 on Windows.")

PyInstaller.__main__.run([
    "--onedir", "--windowed", "--noupx", "--name", "PhotoSweep",
    "--paths", "src", "--specpath", "build", "--workpath", "build/frozen",
    "--distpath", "build/candidate", "--add-data", str(ROOT / "src/photosweep/layout.onnx") + ";photosweep",
    "--exclude-module", "onnx", "--exclude-module", "pytest",
    "--exclude-module", "tkinter", "--exclude-module", "matplotlib",
    "--hidden-import", "PySide6.QtSvg", "--hidden-import", "scipy.fftpack",
    "--collect-all", "av", "--collect-binaries", "onnxruntime",
    "tools/launcher.py",
])

out = ROOT / "build/candidate/PhotoSweep"
shutil.copyfile("LICENSE", out / "LICENSE.txt")
notices = out / "notices"
notices.mkdir(exist_ok=True)
shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", notices / "Python.txt")
packages = ("av ImageHash numpy onnxruntime opencv-python-headless pillow PySide6 "
            "PySide6_Essentials PySide6_Addons PyWavelets scipy shiboken6 "
            "pyinstaller packaging protobuf flatbuffers psutil").split()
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
