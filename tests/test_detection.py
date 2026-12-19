import os
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from photosweep import detection
from photosweep.features import TextStats, executable, recognize
from photosweep.scanner import Cancelled, scan
from photosweep.takeout import import_takeouts
from test_app import snapshot, wait_scan


def fixture_image(screen):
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


@pytest.fixture
def mixed(tmp_path):
    folder = tmp_path / "input"
    folder.mkdir()
    fixture_image(True).save(folder / "phone.png")
    Image.new("RGB", (72, 70), "black").save(folder / "dark.png")
    (folder / "broken.png").write_bytes(b"corrupt")
    (folder / "video.mp4").write_bytes(b"ignored")
    z = tmp_path / "takeout.zip"
    data = BytesIO()
    fixture_image(False).save(data, format="PNG")
    with ZipFile(z, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("Takeout/Google Photos/photo.png", data.getvalue())
    return folder, z


def run(items):
    return detection.detect(items, lambda: False, lambda msg: None)


@pytest.mark.skipif(not executable(), reason="English Tesseract required")
def test_local_ocr_and_model(mixed, tmp_path):
    before = snapshot(tmp_path)
    items = import_takeouts(mixed, lambda: False, lambda n: None).items
    result = run(items)
    assert result.processed == 3
    assert len(result.issues) == 1, result.issues
    assert result.counts() == {"Screenshot": 1, "Document": 1, "Quality": 1}, [
        (f.item.path, f.reasons) for f in result.findings]
    for finding in result.findings:
        assert finding.preview
        assert "PrivateReference" not in str(finding.reasons)
        if "Quality" not in finding.categories:
            assert "model score" in finding.reasons[0]
    assert snapshot(tmp_path) == before


def test_quality_and_negative():
    session = detection.classifier()
    rng = np.random.default_rng(111)
    rgb = rng.integers(0, 255, (480, 640, 3), dtype=np.uint8)
    assert not detection.predict(session, rgb, (640, 480), "photo.png", TextStats())[0]
    gradient = np.tile(np.linspace(30, 230, 640, dtype=np.uint8)[None, :, None], (480, 1, 3))
    categories, reasons = detection.predict(session, gradient, (640, 480), "blur.png", TextStats())
    assert categories == ("Quality",)
    assert "blur" in str(reasons)
    white = np.full_like(rgb, 255)
    assert "Nearly white" in detection.predict(session, white, (640, 480), "x", TextStats())[1]


def test_no_ocr_and_failure(mixed, monkeypatch):
    folder, _ = mixed
    fixture_image(True).save(folder / "Screenshot-001.png")
    items = scan(folder, lambda: False, lambda n: None).items
    monkeypatch.setattr(detection, "executable", lambda: None)
    fallback = run(items)
    assert fallback.warnings
    assert fallback.counts() == {"Screenshot": 1, "Quality": 1}
    monkeypatch.setattr(detection, "executable", lambda: "unavailable")

    def timeout(*args):
        raise TimeoutError

    monkeypatch.setattr(detection, "recognize", timeout)
    assert len(run(items).issues) == 4
    with pytest.raises(Cancelled):
        detection.detect(items, lambda: True, lambda n: None)


@pytest.mark.skipif(not executable(), reason="English Tesseract required")
def test_ocr_timeout():
    with pytest.raises(TimeoutError):
        recognize(executable(), np.zeros((300, 300), np.uint8), lambda: None, timeout=0)


@pytest.mark.skipif(not executable(), reason="English Tesseract required")
def test_review_window(tmp_path, mixed):
    from PySide6.QtWidgets import QApplication
    from photosweep.window import Window
    app = QApplication.instance() or QApplication([])
    db = tmp_path / "history.sqlite"
    w = Window(db)
    w.show()
    w.add_sources(mixed)
    w.run_import.click()
    wait_scan(app, w)
    w.nav.button(5).click()
    panel = w.images
    panel.run.click()
    assert not w.review.run.isEnabled()
    wait_scan(app, w, timeout=55)
    panel.category.setCurrentText("Document")
    assert "1 document ·" in panel.summary.text()
    assert panel.rows.rowCount() == 1
    assert not panel.preview.pixmap().isNull()
    assert "model score" in panel.detail.toPlainText()
    panel.dismiss.click()
    assert not panel.rows.rowCount()
    panel.category.setCurrentText("Dismissed")
    assert panel.rows.rowCount() == 1
    panel.dismiss.click()
    assert not panel.dismissed
    panel.category.setCurrentText("Read issues")
    assert "broken.png" in panel.detail.toPlainText()
    previous = panel.report
    panel.run.click()
    panel.run.click()
    wait_scan(app, w)
    assert panel.report is previous
    assert w.records.rowCount() == 1
    assert all(value not in db.read_bytes() for value in (b"PrivateReference", b"phone.png", b"photo.png"))
    w.start_scan(mixed[0])
    wait_scan(app, w)
    assert not panel.report.findings
    w.close()
