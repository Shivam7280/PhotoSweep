import json
import os
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import av
import pytest
from PIL import Image

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from photosweep import timeline
from photosweep.metadata import locate
from photosweep.scanner import Cancelled, Media
from photosweep.takeout import Imported, Metadata, import_takeouts
from photosweep.timeline import filename_date, parse_date, plan, reconcile, recover
from test_app import snapshot, wait_scan


def jpeg(date="2024:01:01 00:15:00"):
    exif = Image.Exif()
    exif[36867] = date
    exif[36881] = "+05:30"
    data = BytesIO()
    Image.new("RGB", (80, 60), "orange").save(data, "JPEG", exif=exif)
    return data.getvalue()


def video():
    data = BytesIO()
    with av.open(data, "w", format="mp4") as out:
        out.metadata["creation_time"] = "2019-04-07T16:20:35Z"
        stream = out.add_stream("mpeg4", rate=5)
        stream.cctx.width, stream.cctx.height = 80, 60
        stream.cctx.pix_fmt = "yuv420p"
        image = Image.new("RGB", (80, 60), "navy")
        for packet in stream.encode(av.VideoFrame.from_image(image)):
            out.mux(packet)
        for packet in stream.encode():
            out.mux(packet)
    return data.getvalue()


@pytest.fixture
def batch(tmp_path):
    folder = tmp_path / "local"
    folder.mkdir()
    (folder / "same.jpg").write_bytes(jpeg())
    archive = tmp_path / "takeout.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        z.writestr("photos/same.jpg", jpeg())
        z.writestr("photos/same.jpg.json", json.dumps({
            "title": "same.jpg", "photoTakenTime": {"timestamp": "1577836800"}}))
        z.writestr("photos/clip.mp4", video())
        z.writestr("photos/unknown.png", b"corrupt")
    return folder, archive


def results(batch):
    items = import_takeouts(batch, lambda: False, lambda n: None).items
    return recover(items, lambda: False, lambda n: None)


def test_timeline_sources(batch, tmp_path):
    before = snapshot(tmp_path)
    rows = plan(results(batch))
    assert len(rows) == 4
    assert rows[0].selected.display() == "2019-04-07 16:20:35Z"
    assert rows[0].destination == "2019/04/clip.mp4"
    assert rows[1].selected.display() == "2024-01-01 00:15:00+05:30"
    assert rows[1].destination == "2024/01/same.jpg"
    assert rows[2].destination == "2024/01/same (2).jpg"
    assert rows[2].status == "Conflict"
    assert rows[3].status == "Undated"
    assert any("Embedded metadata unavailable" in note for note in rows[3].notes)
    assert rows[3].destination == "Undated/unknown.png"
    if locate("exiftool"):
        assert rows[1].selected.source == "ExifTool original"
    if locate("ffprobe"):
        assert rows[0].selected.source == "FFprobe creation"
    converted = plan(rows, 1, True)
    assert converted[1].destination == "2023/12/31/same.jpg"
    assert snapshot(tmp_path) == before


def test_missing_tools(batch, monkeypatch):
    monkeypatch.setattr(timeline, "locate", lambda name: None)
    rows = plan(results(batch))
    assert rows[0].selected.source == "PyAV creation"
    assert rows[1].selected.source == "Pillow original"
    assert all(row.notes for row in rows)


def test_dates_and_timezones():
    assert parse_date("2023:02:29 14:11:00") is None
    assert parse_date("0000:00:00 00:00:00") is None
    assert parse_date("2020:05:06 14:00:00", "+99:00") is None
    assert parse_date("2020-05-06T14:00:00+01:60") is None
    assert parse_date("2020-05-06T14:00:00", "-14:01") is None
    assert filename_date("IMG_20240229_203045.jpg").display() == "2024-02-29 20:30:45"
    assert filename_date("Screenshot 2020-01-02.png").display() == "2020-01-02"
    assert filename_date("IMG_20230229.jpg") is None
    meta = Metadata("photo.json", "photo.jpg", "2023-12-31 18:45:00", "", "")
    item = Imported("photo.jpg", "Photo", 0, Path("."), "Matched", meta)
    fields = {"DateTimeOriginal": "2024:01:01 00:15:00", "OffsetTimeOriginal": "+05:30"}
    entry = reconcile(item, fields, "ExifTool", [])
    assert not entry.conflict
    assert entry.selected.date.astimezone(UTC) == datetime(2023, 12, 31, 18, 45, tzinfo=UTC)
    fields.pop("OffsetTimeOriginal")
    entry = reconcile(item, fields, "ExifTool", [])
    assert entry.conflict and entry.notes
    assert entry.selected.display(True) == "2024-01-01 00:15:00"


def test_priorities_and_undated():
    meta = Metadata("x.json", "x.mp4", "2022-02-03 12:13:14", "2025-02-03 12:13:14", "")
    item = Imported("x.mp4", "Video", 0, Path("."), "Matched", meta)
    row = reconcile(item, [{"creation_time": "2021-01-01T00:00:00Z"}], "FFprobe", [])
    assert row.selected.source == "Takeout capture" and row.conflict
    creation = Metadata("x.json", "x.mp4", "", meta.created, "")
    item = Imported("x.mp4", "Video", 0, Path("."), "Matched", creation)
    assert reconcile(item, [], "FFprobe", []).selected is None
    estimate = reconcile(Media("IMG_20210630.jpg", "Photo", 1), {}, "", [])
    assert estimate.status == "Estimated"
    assert plan([estimate], 2)[0].destination == "2021/IMG_20210630.jpg"


def test_windows_names_and_cancellation():
    entries = [timeline.Entry(Media(name, "Photo", 0))
               for name in ("A/CON.jpg", "B/x.png", "C/X.png", "D/X (2).png", "E/a?.jpg")]
    paths = [row.destination.casefold() for row in plan(entries)]
    assert len(set(paths)) == 5
    assert "undated/_con.jpg" in paths and "undated/a_.jpg" in paths
    with pytest.raises(Cancelled):
        recover([], lambda: True, lambda n: None)


def test_timeline_window(tmp_path, batch):
    from PySide6.QtWidgets import QApplication
    from photosweep.window import Window

    app = QApplication.instance() or QApplication([])
    database = tmp_path / "history.sqlite"
    w = Window(database)
    w.show()
    view = w.timeline
    assert not view.run.isEnabled()
    w.add_sources(batch)
    w.run_import.click()
    wait_scan(app, w)
    w.nav.button(6).click()
    view.run.click()
    assert not w.images.run.isEnabled() and not w.review.run.isEnabled()
    wait_scan(app, w, timeout=60)
    assert view.model.rowCount() == 4
    view.filter.setCurrentText("Conflict")
    assert view.model.rowCount() == 1
    assert "Takeout capture" in view.detail.toPlainText()
    assert view.model.index(0, 3).data().endswith("same (2).jpg")
    view.choice.activated.emit(2)
    assert view.model.rowCount() == 0
    view.filter.setCurrentText("Reviewed")
    view.layout_choice.setCurrentIndex(1)
    assert view.model.index(0, 3).data() == "2020/01/01/same.jpg"
    view.choice.activated.emit(view.choice.count() - 1)
    assert view.model.index(0, 3).data() == "Undated/same.jpg"
    previous = view.entries
    view.run.click()
    view.run.click()
    wait_scan(app, w)
    assert view.entries is previous
    assert w.records.rowCount() == 1 and b"same.jpg" not in database.read_bytes()
    w.start_scan(batch[0])
    wait_scan(app, w)
    assert not view.entries
    w.close()

def test_active_reader_cancel_and_timeout():
    import sys
    from photosweep.metadata import run_json

    calls = 0

    def interrupt():
        nonlocal calls
        calls += 1
        if calls > 1:
            raise Cancelled

    sleeper = [sys.executable, "-c", "import time; time.sleep(10)"]
    with pytest.raises(Cancelled):
        run_json(sleeper, b"test", interrupt)
    with pytest.raises(TimeoutError):
        run_json(sleeper, b"test", lambda: None, timeout=0)


def test_subsecond_order_and_estimates():
    rows = [reconcile(Media(f"{name}.jpg", "Photo", 0),
                      {"CreateDate": f"2024:01:01 10:00:00.{fraction}"}, "ExifTool", [])
            for name, fraction in [("a", "900"), ("b", "100")]]
    ordered = plan(rows)
    assert ordered[0].item.path == "b.jpg"
    assert ordered[0].status == "Estimated"
    assert ordered[0].selected.display().endswith(".100000")

def test_valid_undated_image(tmp_path):
    from photosweep.scanner import scan

    Image.new("RGB", (50, 40), "pink").save(tmp_path / "plain.png")
    items = scan(tmp_path, lambda: False, lambda n: None).items
    row, = recover(items, lambda: False, lambda n: None)
    assert row.status == "Undated"
    assert "No usable capture date found." in row.notes
    assert not any("Embedded metadata unavailable" in note for note in row.notes)
