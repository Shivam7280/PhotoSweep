"""Generate two private rehearsal archives. No user inputs or network access."""

from datetime import UTC, datetime
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image, ImageDraw, ImageFont

if __package__:
    from .trial_data import make_archives
else:
    from trial_data import make_archives


def sample_page(screen):
    image = Image.new("RGB", (620, 1140) if screen else (800, 1040), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=32)
    if screen:
        draw.rectangle((0, 0, 620, 110), fill="#18395a")
        draw.text((30, 38), "10:30     Messages", fill="white", font=font)
        for i, line in enumerate(["Inbox", "Search", "Send", "Contacts", "Notifications", "Privacy"]):
            y = 150 + i * 110
            draw.rectangle((30, y, 75, y+45), fill="#b64b62")
            draw.text((120, y), line, fill="#101010", font=font)
    else:
        for i, line in enumerate(["INVOICE 2035", "Order date 25 March", "Quantity   Price",
                                  "Shipping and handling", "PrivateReference 518",
                                  "Subtotal 45.00", "Tax 5.00", "Total amount due 50.00",
                                  "Thank you for your payment"]):
            draw.text((80, 70 + i * 70), line, fill="#181818", font=font)
    return image


def landscape():
    photo = Image.new("RGB", (3264, 2448), "#a2d9ed")
    paint = ImageDraw.Draw(photo)
    paint.ellipse((2050, 280, 2770, 1000), fill="#ffe090")
    paint.polygon([(0, 1250), (1240, 400), (2360, 1440), (3264, 760),
                   (3264, 2448), (0, 2448)], fill="#367a75")
    paint.polygon([(0, 900), (1800, 1680), (3264, 1250), (3264, 2448), (0, 2448)], fill="#174354")
    paint.rectangle((0, 1780, 3264, 2448), fill="#54afbb")
    # Fixed luminance noise gives the large JPEG fine detail to verify after copying.
    rgb = np.array(photo, dtype=np.int16)
    noise = np.random.default_rng(22).integers(-12, 13, size=rgb.shape[:2], dtype=np.int16)
    rgb += noise[:, :, None]
    return Image.fromarray(rgb.clip(0, 255).astype("uint8"))


def generate(folder):
    """Create a new rehearsal in an existing private working directory."""
    make_archives(folder)
    photo = landscape()
    exif = Image.Exif()
    exif[36867] = "2019:06:11 09:15:30"
    exif[36881] = "+05:30"
    capture = int(datetime.fromisoformat("2019-06-11T09:15:30+05:30").timestamp())

    def encoded(image, fmt, **opts):
        buffer = BytesIO()
        image.save(buffer, fmt, **opts)
        return buffer.getvalue()

    original = encoded(photo, "JPEG", quality=94, exif=exif)
    other = encoded(photo, "JPEG", quality=78, exif=exif)
    for label, extra in (
        ("A", [("lake.jpg", original, capture), ("phone.png", encoded(sample_page(True), "PNG"), 1640995200)]),
        ("B", [("lake-backup.jpg", original, capture), ("lake-edit.jpg", other, capture),
               ("page.png", encoded(sample_page(False), "PNG"), 1609459200)]),
    ):
        with ZipFile(folder / f"Account-{label}.zip", "a", ZIP_DEFLATED) as z:
            for name, data, timestamp in extra:
                member = "Takeout/Google Photos/Album/" + name
                z.writestr(member, data)
                z.writestr(member + ".json", json.dumps({
                    "title": name, "photoTakenTime": {"timestamp": str(timestamp)},
                }))


def benchmark():
    """Measure the complete engine on copies of the generated practice archives."""
    from collections import Counter
    from hashlib import sha256
    from shutil import copytree
    from tempfile import TemporaryDirectory
    from threading import Event, Thread
    from time import perf_counter

    import psutil

    from photosweep.analysis import analyze
    from photosweep.detection import detect
    from photosweep.export import Account, collection, distribute, export, redundant_copies, verify
    from photosweep.takeout import import_takeouts
    from photosweep.timeline import plan, recover

    def check(test, message):
        if not test:
            raise RuntimeError(message)

    def idle(*args):
        return False

    def snapshot(files):
        return [(sha256(f.read_bytes()).digest(), f.stat().st_mtime_ns) for f in files]

    with TemporaryDirectory(prefix="PhotoSweep-generated-") as tmp:
        base = Path(tmp)
        original = base / "Generated"
        generate(original)
        copies = copytree(original, base / "Working")
        sources = sorted(copies.glob("*.zip"))
        archives = sorted(original.glob("*.zip")) + sources
        before = snapshot(archives)
        check(len(sources) == 2 and before[:2] == before[2:], "Working copies differ")
        expected = {}
        media_bytes = 0
        for source in sources:
            with ZipFile(source) as z:
                for member in z.namelist():
                    if member.endswith(".json"):
                        continue
                    data = z.read(member)
                    media_bytes += len(data)
                    suffix = ".json" if member + ".json" in z.namelist() else ".supplemental-metadata.json"
                    taken = int(json.loads(z.read(member + suffix))["photoTakenTime"]["timestamp"])
                    expected[sha256(data).digest()] = taken

        accounts = []
        for label, capacity in [("A", 5_000_000), ("B", 3_000_000)]:
            folder = base / label
            folder.mkdir()
            accounts.append(Account(label, folder, capacity))

        proc = psutil.Process()
        baseline = proc.memory_info().rss
        peak = baseline
        stopped = Event()

        def sample():
            nonlocal peak
            while not stopped.is_set():
                size = proc.memory_info().rss
                for child in proc.children(recursive=True):
                    try:
                        size += child.memory_info().rss
                    except psutil.Error:
                        pass
                peak = max(peak, size)
                stopped.wait(0.05)

        seconds = {}
        clock = perf_counter()

        def lap(name):
            nonlocal clock
            now = perf_counter()
            seconds[name] = round(now - clock, 4)
            clock = now

        monitor = Thread(target=sample, daemon=True)
        monitor.start()
        try:
            report = import_takeouts(sources, idle, idle)
            lap("import")
            check(report.counts == {"Matched": 10} and not report.skipped and not report.issues, "Import")
            media = report.items
            results = analyze(media, idle, idle)
            lap("duplicates")
            check(not results.issues and len(results.exact) == 2 and
                  all(len(group) == 2 and {m.source for m in group} == set(sources)
                      for group in results.exact), "Cross-account duplicates")
            check(any("lake" in a.path and "lake" in b.path for a, b, _ in results.similar), "Visual match")
            images = detect(media, idle, idle)
            lap("image_review")
            check(images.processed == 9 and not images.issues and not images.warnings,
                  f"Image review failed ({images.processed}/9) · {images.warnings} · "
                  f"{[issue.split(' · ')[0] for issue in images.issues]}")
            for name, label in (("page.png", "Document"), ("phone.png", "Screenshot")):
                check(any(f.item.path.endswith(name) and label in f.categories and
                          "model score" in f.reasons[0] for f in images.findings), "OCR or ONNX label")
            entries = plan(recover(media, idle, idle))
            lap("dates")
            skip, held = redundant_copies(results.exact, set(), entries)
            check(len(skip) == 2 and not held, "Duplicate selection")
            selected = [f for f in collection(media, entries, restore_times=True) if f.item not in skip]
            check(len(selected) == 8 and all(f.modified_ns is not None for f in selected), "Capture dates")
            batches = distribute(selected, accounts)
            lap("allocation")
            check(all(0 < b.size <= b.account.capacity for b in batches), "Quota")
            roots = export(batches, sources, idle, idle)
            lap("export_and_verify")
            check(len(roots) == 2 and sum(verify(r, idle, idle) for r in roots) == 8, "Manifest verification")
            lap("recheck")
        finally:
            stopped.set()
            monitor.join()

        paths = [p for root in roots for p in (root / "Media").rglob("*") if p.is_file()]
        folders = Counter()
        jpegs = 0
        for path in paths:
            digest = sha256(path.read_bytes()).digest()
            check(digest in expected, "Unexpected or changed media")
            timestamp = expected.pop(digest)
            check(path.stat().st_mtime_ns == timestamp * 1_000_000_000, "Incorrect copy time")
            folder = path.parent.relative_to(path.parents[2]).as_posix()
            check(folder == datetime.fromtimestamp(timestamp, UTC).strftime("%Y/%m"), "Wrong date folder")
            folders[folder] += 1
            if path.suffix == ".jpg":
                with Image.open(path) as image:
                    image.load()
                    fields = image.getexif()
                    check(image.size == (3264, 2448) and fields[36867] == "2019:06:11 09:15:30"
                          and fields[36881] == "+05:30", "JPEG dimensions or EXIF changed")
                jpegs += 1
        check(not expected and jpegs == 2 and before == snapshot(archives), "Incomplete export or input change")
        output = sum(p.stat().st_size for p in paths)
        check(media_bytes - output == results.extra_bytes, "Unexpected media savings")
        return dict(inputs=len(media), copies=len(paths), source_bytes=media_bytes, export_bytes=output,
                    saved_bytes=media_bytes - output, exact_groups=len(results.exact),
                    similar_pairs=len(results.similar), classifications=images.counts(), folders=folders,
                    jpeg_exif_verified=jpegs, verified_copy_times=len(paths), inputs_unchanged=True,
                    accounts=[dict(files=len(b.files), used=b.size, capacity=b.account.capacity) for b in batches],
                    seconds=seconds, baseline_rss=baseline, sampled_peak_tree_rss=peak)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true", help="Run a temporary pilot with English OCR and psutil")
    if parser.parse_args().benchmark:
        print(json.dumps(benchmark(), indent=2))
    else:
        root = Path(__file__).resolve().parents[1] / "local"
        if root.resolve() != root:
            raise ValueError("Choose a checkout without a linked local directory")
        root.mkdir(exist_ok=True)
        generate(root / "Sample Takeout")
        print("Created two synthetic archives under local/Sample Takeout.")
