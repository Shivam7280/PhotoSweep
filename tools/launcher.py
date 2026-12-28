"""Entry point for the frozen application and its isolated launch test."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

if not getattr(sys, "frozen", False) and sys.flags.isolated:
    base = Path(__file__).resolve().parent
    sys.path.insert(0, str(base))
    if sys.flags.no_site:
        sys.path.insert(1, str(base / "runtime"))

from photosweep.__main__ import main


def smoke():
    from PySide6.QtWidgets import QApplication
    from PIL import Image
    from photosweep.analysis import analyze
    from photosweep.detection import classifier
    from photosweep.features import measure, TextStats
    from photosweep.export import Account, collection, distribute, export, verify
    from photosweep.takeout import import_takeouts
    from photosweep.timeline import recover, plan
    from photosweep.history import History
    from zipfile import ZipFile, ZIP_DEFLATED
    from photosweep.scanner import scan
    from photosweep.window import Window
    import av
    import numpy as np

    app = QApplication([])
    app.setStyle("Fusion")
    with TemporaryDirectory(prefix="PhotoSweep-test-") as tmp:
        root = Path(tmp)
        history = History(root / "test.sqlite")
        history.record((4, 1, 2048), 0)
        window = Window(root / "test.sqlite")
        if window.history.recent()[0][1:] != (4, 1, 2048, 0):
            raise RuntimeError("Existing history unavailable")
        if getattr(sys, "frozen", False):
            from zoneinfo import ZoneInfo
            from photosweep.features import executable, recognize
            from photosweep.timeline import localize
            from datetime import datetime, timedelta
            if localize(datetime(2024, 1, 1), ZoneInfo("Asia/Kolkata")).utcoffset() != timedelta(hours=5, minutes=30):
                raise RuntimeError("Time zone data missing")
            if window.pages.count() != 8 or not executable():
                raise RuntimeError("Incomplete desktop")
            from PIL import ImageDraw, ImageFont
            page = Image.new("L", (900, 250), 255)
            ImageDraw.Draw(page).text((10, 45), "Invoice payment total amount", fill=0,
                                      font=ImageFont.load_default(size=45))
            if recognize(executable(), np.asarray(page), lambda: None).document < 2:
                raise RuntimeError("English OCR failed")
        window.show()
        app.processEvents()
        if not window.isVisible() or not av.library_versions:
            raise RuntimeError("Native launch failed")
        folder = root / "photos"
        folder.mkdir()
        image = Image.new("RGB", (80, 80), "green")
        image.save(folder / "a.png")
        image.save(folder / "b.png")
        values, _ = measure(np.array(image), "a.png", TextStats())
        classifier().run(None, {"features": values[None, :]})

        def noop(*args):
            return False

        inventory = scan(folder, noop, noop)
        result = analyze(inventory.items, noop, noop)
        if result.issues or len(result.exact) != 1:
            raise RuntimeError(str(result.issues))
        archive = root / "input.zip"
        with ZipFile(archive, "w", ZIP_DEFLATED) as z:
            z.write(folder / "a.png", "sample.png")
            z.writestr("sample.png.json", '{"title":"sample.png","photoTakenTime":{"timestamp":"1704067200"}}')
        sources = [folder, archive]
        report = import_takeouts(sources, noop, noop)
        rows = plan(recover(report.items, noop, noop))
        if len(rows) != 3 or rows[0].destination != "2024/01/sample.png":
            raise RuntimeError("Takeout recovery failed")
        history = History(root / "test.sqlite")
        history.record(report.summary(), report.skipped)
        if not history.recent():
            raise RuntimeError("History failed")
        files = collection(report.items, rows)
        batches = distribute(files, [Account("A", root, 10000), Account("B", root, 10000)])
        outputs = export(batches, sources, noop, noop)
        if len(outputs) != 2 or sum(verify(p, noop, noop) for p in outputs) != 3:
            raise RuntimeError("Export failed")
        window.close()
        app.processEvents()
    return 0


if __name__ == "__main__":
    sys.exit(smoke() if sys.argv[1:] == ["--self-test"] else main())
