"""Synthetic inputs for installed application trials. Never scan a user library."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile


def make_archives(folder):
    import av
    from PIL import Image

    folder.mkdir()
    clip = BytesIO()
    with av.open(clip, "w", format="mp4") as container:
        stream = container.add_stream("mpeg4", rate=5)
        stream.cctx.width, stream.cctx.height = 96, 72
        stream.cctx.pix_fmt = "yuv420p"
        for color in ("navy", "teal", "green"):
            frame = av.VideoFrame.from_image(Image.new("RGB", (96, 72), color))
            for packet in stream.encode(frame):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)

    def photo(color):
        data = BytesIO()
        Image.new("RGB", (100, 80), color).save(data, "PNG")
        return data.getvalue()

    shared = photo("orange")
    accounts = [
        [("shared.png", shared, 1577836800), ("photo.png", photo("blue"), 1704067200)],
        [("copy.png", shared, 1577836800), ("photo.png", photo("violet"), 1704153600),
         ("clip.mp4", clip.getvalue(), 1672531200)],
    ]
    for label, files in zip(("A", "B"), accounts, strict=True):
        with ZipFile(folder / f"Account-{label}.zip", "x", ZIP_DEFLATED) as archive:
            for name, data, timestamp in files:
                path = "Takeout/Google Photos/Album/" + name
                archive.writestr(path, data)
                suffix = ".json" if label == "A" else ".supplemental-metadata.json"
                archive.writestr(path + suffix, json.dumps({
                    "title": name, "photoTakenTime": {"timestamp": str(timestamp)},
                }))


def seed(folder):
    from photosweep.history import History

    folder.mkdir()
    History(folder / "history.sqlite3").record((4, 1, 2048), 0)
    (folder / "settings.ini").write_text("[view]\nlayout=month\n", encoding="ascii")
    (folder / "preferences.json").write_text('{"utc":true}', encoding="ascii")
    make_archives(folder / "library")


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def exercise(folder, output):
    from photosweep.analysis import analyze
    from photosweep.export import Account, collection, distribute, export, verify
    from photosweep.history import History
    from photosweep.takeout import import_takeouts
    from photosweep.timeline import plan, recover

    def noop(*args):
        return False

    check(History(folder / "history.sqlite3").recent()[0][1:] == (4, 1, 2048, 0), "History changed")
    sources = [folder / "library" / f"Account-{i}.zip" for i in ("A", "B")]
    report = import_takeouts(sources, noop, noop)
    check(len(report.items) == 5 and all(m.status == "Matched" for m in report.items), "Bad sidecar match")
    analysis = analyze(report.items, noop, noop)
    check(not analysis.issues and len(analysis.exact) == 1, "Duplicate analysis failed")
    group, = analysis.exact
    check(len(group) == 2 and {m.source for m in group} == set(sources), "Wrong duplicate group")
    entries = plan(recover(report.items, noop, noop))
    files = [f for f in collection(report.items, entries, restore_times=True) if f.item != group[1]]
    expected = {}
    for source in sources:
        with ZipFile(source) as z:
            for name in z.namelist():
                if name.endswith(".json"):
                    timestamp = int(json.loads(z.read(name))["photoTakenTime"]["timestamp"])
                    media = name.removesuffix(".json").removesuffix(".supplemental-metadata")
                    expected[sha256(z.read(media)).hexdigest()] = timestamp
    check(len(files) == len(expected) == 4, "Wrong number of unique media")
    folders = {1577836800: "2020/01", 1704067200: "2024/01", 1704153600: "2024/01", 1672531200: "2023/01"}
    output.mkdir()
    accounts = []
    for name in ("one", "two"):
        destination = output / name
        destination.mkdir()
        accounts.append(Account(name, destination, 1_000_000))
    roots = export(distribute(files, accounts), sources, noop, noop)
    check(len(roots) == 2 and sum(verify(r, noop, noop) for r in roots) == 4, "Export failed")
    for root in roots:
        for path in (root / "Media").rglob("*"):
            if path.is_file():
                timestamp = expected.pop(sha256(path.read_bytes()).hexdigest())
                check(path.stat().st_mtime_ns == timestamp * 1_000_000_000, "Wrong copy time")
                check(path.parent.relative_to(root / "Media").as_posix() == folders[timestamp], "Wrong folder")
    check(not expected, "Missing media")


if __name__ == "__main__":
    mode, base = sys.argv[1:]
    root = Path(base)
    if not sys.flags.isolated or mode not in {"seed", "exercise"}:
        raise SystemExit("Use the isolated installer trial harness")
    app = root / "App"
    sys.path.insert(0, str(app))
    if sys.flags.no_site:
        sys.path.insert(1, str(app / "runtime"))
    import photosweep

    check(Path(photosweep.__file__).parent == app / "photosweep", "Wrong package")
    profile = app / "Synthetic Profile"
    if mode == "seed":
        seed(profile)
    else:
        exercise(profile, root / "Verified exports")
