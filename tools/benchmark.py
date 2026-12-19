"""Run a real synthetic library workload. Only this run's temporary tree is used."""

import argparse
import json
import platform
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZIP_STORED, ZipFile

import psutil
from PIL import Image, ImageDraw

from photosweep.analysis import analyze
from photosweep.export import Account, collection, distribute, export
from photosweep.library import Library
from photosweep.scanner import scan
from photosweep.takeout import import_takeouts
from photosweep.timeline import plan, reconcile


def fixture(index):
    image = Image.new("RGB", (96, 72), (index % 256, 128, 64))
    ImageDraw.Draw(image).text((8, 20), str(index), fill="white")
    buffer = BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def run(count):
    process = psutil.Process()
    print(platform.system(), platform.machine(), platform.python_version(), flush=True)

    def timed(label, operation):
        start = perf_counter()
        result = operation()
        info = process.memory_info()
        peak = getattr(info, "peak_wset", info.rss)
        print(f"{label}: {perf_counter()-start:.3f}s, RSS {info.rss/2**20:.1f} MiB, "
              f"peak {peak/2**20:.1f} MiB", flush=True)
        return result

    def noop(*args):
        return False

    with TemporaryDirectory(prefix="photosweep-benchmark-") as temporary:
        root = Path(temporary)
        folder = root / "generated"
        folder.mkdir()
        samples = [fixture(i) for i in range(256)]
        local_count = min(count, 5000)
        for i in range(local_count):
            (folder / f"image-{i}.png").write_bytes(samples[i % len(samples)])
        local = timed(f"Scan {local_count}", lambda: scan(folder, noop, noop))
        assert len(local.items) == local_count
        matches = timed(f"Duplicate and visual {local_count}",
                        lambda: analyze(local.items, noop, noop))
        assert not matches.issues
        assert sum(len(g)-1 for g in matches.exact) == max(0, local_count-256)
        archive = root / "synthetic.zip"
        with ZipFile(archive, "w", ZIP_STORED) as z:
            for i in range(count):
                name = f"Album-{i//1000}/IMG_{i:06}.png"
                z.writestr(name, samples[i % len(samples)])
                if i % 5 == 0:
                    z.writestr(name + ".json", '{"photoTakenTime":{"timestamp":"1704067200"}}')
        report = timed(f"Import {count}", lambda: import_takeouts([archive], noop, noop))
        assert len(report.items) == count and report.counts["Matched"] == (count+4)//5
        library = Library()
        library.items = report.items
        timed("Filter", lambda: library.filter("IMG_0001", "Photo"))
        flat = timed("Flat preview", lambda: collection(report.items, []))
        assert len(flat) == count
        del flat
        rows = timed("Timeline from sidecars", lambda: plan([
            reconcile(m, {}, "", []) for m in report.items]))
        accounts = [Account(f"Test-{i}", root, 10**10) for i in range(3)]
        files = timed("Timeline snapshot", lambda: collection(report.items, rows))
        batches = timed("Allocate", lambda: distribute(files, accounts))
        assert sum(len(b.files) for b in batches) == count
        selected = files[:min(1000, count)]
        roots = timed(f"Copy and verify {len(selected)}", lambda: export(
            distribute(selected, accounts), (archive,), noop, noop))
        assert sum(len(list((r/"Media").rglob("*.png"))) for r in roots) == len(selected)
        print("All workload assertions passed.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=100_000)
    run(parser.parse_args().count)
