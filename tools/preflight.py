"""Read-only checks executed before Inno changes the destination."""

from hashlib import sha256
from pathlib import Path
import stat
import sys


def check_path(path):
    for part in (path, *path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Linked installation path")


def check_upgrade(root, manifest):
    check_path(root)
    for line in manifest.splitlines():
        digest, name = line.split("  ", 1)
        path = root / name
        check_path(path)
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 2_000_000:
            raise ValueError(f"Unexpected file type for {name}")
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed installation file {name}")
    for name in ("unins000.exe", "unins000.dat", "runtime"):
        check_path(root / name)
    if not all((root / name).is_file() for name in ("unins000.exe", "unins000.dat")):
        raise ValueError("Missing previous uninstall log")
    notice = root / "notices/Inno-Setup.txt"
    check_path(notice)
    if notice.exists():
        raise ValueError("Existing notice conflict")


def main():
    if sys.version_info[:2] != (3, 12) or sys.maxsize <= 2**32 or not sys.flags.isolated:
        raise SystemExit(2)
    target = Path(sys.argv[1])
    try:
        check_path(target)
        if sys.flags.no_site:
            manifest = Path(__file__).with_name("upgrade-080.txt").read_text("ascii")
            check_upgrade(target, manifest)
            sys.path.insert(0, str(target / "runtime"))
        elif target.exists():
            raise ValueError("Existing folder")
    except (OSError, ValueError):
        raise SystemExit(3) from None

    import av, cv2, imagehash, numpy, onnxruntime, pywt, scipy.fftpack
    from PySide6 import QtSvgWidgets, QtWidgets
    from PIL import Image


if __name__ == "__main__":
    main()
