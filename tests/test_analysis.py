import os
from io import BytesIO
from zipfile import ZipFile

import av
import pytest
from PIL import Image, ImageDraw

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from photosweep import analysis
from photosweep.scanner import Cancelled, scan
from photosweep.takeout import import_takeouts
from test_app import snapshot, wait_scan


def scene():
    im = Image.new("RGB", (320, 240), "skyblue")
    draw = ImageDraw.Draw(im)
    draw.ellipse((210, 12, 278, 80), fill="yellow")
    draw.polygon([(0, 180), (90, 40), (190, 160), (260, 90), (320, 210),
                  (320, 240), (0, 240)], fill="darkgreen")
    return im


def movie(color):
    data = BytesIO()
    with av.open(data, "w", format="mp4") as out:
        stream = out.add_stream("mpeg4", rate=10)
        stream.cctx.width, stream.cctx.height = 320, 240
        stream.cctx.pix_fmt = "yuv420p"
        for n in range(12):
            image = scene()
            ImageDraw.Draw(image).rectangle((n * 8, 150, n * 8 + 60, 200), fill=color)
            for packet in stream.encode(av.VideoFrame.from_image(image)):
                out.mux(packet)
        for packet in stream.encode():
            out.mux(packet)
    return data.getvalue()


def inventory(root):
    return scan(root, lambda: False, lambda n: None).items


def run(items, **kwargs):
    return analysis.analyze(items, lambda: False, lambda text: None, **kwargs)


@pytest.fixture
def photos(tmp_path):
    folder = tmp_path / "pictures"
    folder.mkdir()
    scene().save(folder / "original.png")
    (folder / "copy.jpg").write_bytes((folder / "original.png").read_bytes())
    scene().resize((240, 180)).save(folder / "small.jpg", quality=87)
    Image.new("RGB", (90, 90), "red").save(folder / "red.png")
    Image.new("RGB", (90, 90), "blue").save(folder / "blue.png")
    return folder


def test_exact_and_visual(photos):
    before = snapshot(photos)
    report = run(inventory(photos))
    assert not report.issues, report.issues
    assert len(report.exact) == len(report.similar) == 1
    assert len(report.exact[0]) == 2
    assert report.extra_bytes == (photos / "original.png").stat().st_size
    a, b, distance = report.similar[0]
    assert a.size != b.size and distance <= 6
    assert report.previews[a] and report.previews[b]
    assert snapshot(photos) == before


def test_videos_in_zip(tmp_path):
    original = movie("red")
    (tmp_path / "clip.mp4").write_bytes(original)
    z = tmp_path / "export.zip"
    with ZipFile(z, "w") as archive:
        archive.writestr("copy.mp4", original)
        archive.writestr("similar.mp4", movie("#fe0101") + b"\0")
        archive.writestr("bad.mp4", b"bad")
    before = snapshot(tmp_path)
    items = import_takeouts([z], lambda: False, lambda n: None).items
    report = run(inventory(tmp_path) + items)
    assert len(report.exact) == 1
    assert len(report.issues) == 1, report.issues
    assert "bad.mp4" in report.issues[0]
    assert len(report.similar) == 1
    assert snapshot(tmp_path) == before


def test_byte_verification(tmp_path, monkeypatch):
    for name, data in zip("abcd", (b"abc", b"def", b"abc", b"abc")):
        (tmp_path / f"{name}.jpg").write_bytes(data)
    monkeypatch.setattr(analysis, "digest", lambda *args: b"same")
    result = run(inventory(tmp_path), visual=False)
    assert len(result.exact) == 1 and len(result.exact[0]) == 3
    assert not result.issues and not result.similar


def test_invalid_and_changed(tmp_path):
    for name in "abc":
        (tmp_path / f"{name}.jpg").write_bytes(b"bad")
    items = inventory(tmp_path)
    (tmp_path / "b.jpg").write_bytes(b"changed")
    result = run(items)
    assert len(result.exact) == 1
    assert len(result.issues) == 2
    with pytest.raises(Cancelled):
        analysis.analyze(items, lambda: True, lambda text: None)


def test_repeated_member_names(tmp_path):
    path = tmp_path / "album.zip"
    with ZipFile(path, "w") as z:
        z.writestr("x.jpg", b"aaa")
        with pytest.warns(UserWarning):
            z.writestr("x.jpg", b"bbb")
        z.writestr("b.jpg", b"bbb")
    items = import_takeouts([path], lambda: False, lambda n: None).items
    results = run(items, visual=False)
    assert len(results.exact) == 1
    assert len(results.exact[0]) == 2
    assert not results.issues


def test_review_desktop(photos, tmp_path):
    from PySide6.QtWidgets import QApplication
    from photosweep.window import Window

    app = QApplication.instance() or QApplication([])
    db = tmp_path / "history.db"
    window = Window(db)
    window.show()
    review = window.review
    assert not review.run.isEnabled()
    window.start_scan(photos)
    wait_scan(app, window)
    window.nav.button(4).click()
    review.run.click()
    wait_scan(app, window)
    assert "byte-identical" in review.detail.toPlainText()
    assert review.rows.rowCount() == 1
    review.tabs.setCurrentIndex(1)
    assert "small.jpg" in review.detail.toPlainText()
    assert all(not label.pixmap().isNull() for label in review.images)
    assert window.records.rowCount() == 1
    assert b"small.jpg" not in db.read_bytes()
    previous = review.result
    review.run.click()
    review.run.click()
    wait_scan(app, window)
    assert review.result is previous
    assert "cancelled" in window.status.text()
    review.mode.setCurrentIndex(3)
    review.run.click()
    wait_scan(app, window)
    assert len(review.result.exact) == 1 and not review.result.similar
    window.start_scan(photos)
    wait_scan(app, window)
    assert not review.result.exact
    window.close()


def test_review_import_and_issues(photos, tmp_path):
    from PySide6.QtWidgets import QApplication
    from photosweep.window import Window

    app = QApplication.instance() or QApplication([])
    path = tmp_path / "takeout.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("Album/export.png", (photos / "original.png").read_bytes())
        archive.writestr("Album/export.png.json", '{"title":"export.png"}')
        archive.writestr("bad.jpg", b"invalid")
    window = Window(tmp_path / "summary.db")
    window.show()
    window.add_sources([photos, path])
    window.run_import.click()
    wait_scan(app, window)
    window.nav.button(4).click()
    window.review.run.click()
    wait_scan(app, window)
    assert len(window.review.result.exact[0]) == 3
    assert "export.png" in window.review.detail.toPlainText()
    window.review.tabs.setCurrentIndex(2)
    assert "bad.jpg" in window.review.detail.toPlainText()
    window.close()


def test_visual_threshold_and_preview_budget(photos, monkeypatch):
    monkeypatch.setattr(analysis, "PREVIEW_BUDGET", 0)
    result = run(inventory(photos))
    assert result.preview_limit and len(result.similar) == 1
    assert not any(result.previews.values())
    a, b = result.similar[0][:2]
    features = {a: ((0,), b"x", 0, b""), b: ((31,), b"x", 0, b"")}
    matches = analysis.Results()
    analysis.compare_images(features, matches, 3, lambda: None)
    assert not matches.similar
    analysis.compare_images(features, matches, 6, lambda: None)
    assert matches.similar == [(a, b, 5)]
