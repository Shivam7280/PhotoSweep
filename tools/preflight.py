"""Read-only checks executed before Inno changes the destination."""

from hashlib import sha256
from pathlib import Path
import stat
import sys


# All manifests are embedded setup inputs. Refuse an empty, truncated or
# substituted file before any of its paths are used to check an installation.
BASELINES = {
    "0.8.5": ("upgrade-085.txt", "e03d270b023ed306f59c445041f0243494a7b788a0b3df638ead49f53a49c6bd"),
    "0.8.4": ("upgrade-084.txt", "1b159051d5db5854216ad4446984d12b2a542eecf579b29972ea03756b06d675"),
    "0.8.3": ("upgrade-083.txt", "a19bfd548f783a2cac19823855f4be169d363a419ff6beab187b32977833ab86"),
    "0.8.0": ("upgrade-080.txt", "76a357d7a6ae6e861b14495fc048050a30155b9e05f7dfe0505367dc47bb041a"),
    "0.8.1": ("upgrade-081.txt", "ab20e666c8d930a0ff95f6c4147488ae97751640be4d684a22a6a96cdbc36e96"),
    "0.8.2": ("upgrade-082.txt", "1fbd5832e20fc936d7dfe35e4ee6bc4acd685275380dc7877824fa5e1f9761c7"),
}


def check_path(path):
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Linked installation path")


def check_regular(path):
    check_path(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"Unexpected file type for {path.name}")
    return info


def load_manifest(version):
    if version not in BASELINES:
        raise ValueError("Unexpected previous version")
    name, digest = BASELINES[version]
    path = Path(__file__).with_name(name)
    if check_regular(path).st_size > 64_000:
        raise ValueError("Oversized upgrade manifest")
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("Unexpected upgrade manifest")
    return data.decode("ascii")


def check_payload(root, manifest):
    for line in manifest.splitlines():
        digest, name = line.split("  ", 1)
        path = root / name
        info = check_regular(path)
        if info.st_size > 2_000_000 or sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed installation file {name}")


def check_upgrade(root, manifest, *, version="0.8.0", installed_runtime=True):
    if version not in BASELINES or (version == "0.8.0" and not installed_runtime):
        raise ValueError("Unknown upgrade layout")
    check_path(root)
    check_payload(root, manifest)
    # From 0.8.4 the guide belongs to the pinned payload and must match it.
    # Earlier setups never owned the path, so any existing guide is user data.
    if version in {"0.8.4", "0.8.5"}:
        if not any(line.endswith("  MIGRATION.md") for line in manifest.splitlines()):
            raise ValueError("Missing migration guide entry")
    else:
        guide = root / "MIGRATION.md"
        check_path(guide)
        if guide.exists():
            raise ValueError("Existing migration guide conflict")
    # Setup appends to the old uninstall log. A hard link could alter a file
    # outside the installation even if the application payload is pristine.
    for name in ("unins000.exe", "unins000.dat"):
        check_regular(root / name)
    runtime = root / "runtime"
    check_path(runtime)
    if installed_runtime and not runtime.is_dir():
        raise ValueError("Missing previous runtime")
    if version == "0.8.0":
        notice = root / "notices/Inno-Setup.txt"
        check_path(notice)
        if notice.exists():
            raise ValueError("Existing notice conflict")
        return

    # A later release installed over 0.8.0 still owns its original runtime and these
    # files. A standalone install uses site-packages from the selected Python.
    markers = {"provision.py", "windows-runtime.txt"}
    if installed_runtime:
        legacy = load_manifest("0.8.0")
        required = {line.split("  ", 1)[1]: line for line in legacy.splitlines()}
        check_payload(root, "\n".join(required[name] for name in markers))
    else:
        for name in markers | {"runtime"}:
            path = root / name
            check_path(path)
            if path.exists():
                raise ValueError("Mixed runtime layout")


def main():
    if sys.version_info[:2] != (3, 12) or sys.maxsize <= 2**32 or not sys.flags.isolated:
        raise SystemExit(2)
    target = Path(sys.argv[1])
    version = sys.argv[2]
    try:
        check_path(target)
        if version == "fresh":
            if target.exists() or sys.flags.no_site:
                raise ValueError("Existing folder or invalid environment")
        else:
            manifest = load_manifest(version)
            check_upgrade(target, manifest, version=version, installed_runtime=sys.flags.no_site)
            if sys.flags.no_site:
                sys.path.insert(0, str(target / "runtime"))
    except (OSError, ValueError):
        raise SystemExit(3) from None

    import av, cv2, imagehash, numpy, onnxruntime, pywt, scipy.fftpack
    from PySide6 import QtSvgWidgets, QtWidgets
    from PIL import Image


if __name__ == "__main__":
    main()
