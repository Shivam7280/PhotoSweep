import json
import os
import zipfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog

from photosweep.scanner import Cancelled
from photosweep.takeout import MAX_JSON, import_takeouts
from photosweep.window import Window
from test_app import snapshot, wait_scan


def payload(title, taken="1704067200"):
    return json.dumps({"title": title, "photoTakenTime": {"timestamp": taken},
                       "creationTime": {"timestamp": "0"}, "description": "private note"})


def archive(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return path


def collect(*sources, split=False):
    return import_takeouts(sources, lambda: False, lambda count: None, split=split)


@pytest.fixture
def exports(tmp_path):
    folder = tmp_path / "export"
    album = folder / "Takeout" / "Google Photos" / "2024"
    album.mkdir(parents=True)
    (album / "same.JPG").write_bytes(b"photo")
    (album / "same.JPG.json").write_text(payload("same.JPG"))
    (album / "metadata.json").write_text('{"title":"album"}')
    z = archive(tmp_path / "second.zip", {
        "Takeout/Google Photos/2024/same.JPG": b"other",
        "Takeout/Google Photos/2024/same.JPG.supplemental-metadata.json": payload("same.JPG", "1"),
        "Takeout/Google Photos/2024/movie.mp4": b"video",
    })
    return folder, z


def test_multiple_read_only(exports, tmp_path):
    before = snapshot(tmp_path)
    report = collect(*exports, *exports)
    assert report.sources == exports
    assert report.summary() == (2, 1, 15)
    assert report.counts == {"Matched": 2, "Missing": 1}
    assert not report.issues
    by_source = {m.source: m.metadata for m in report.items if m.metadata}
    assert by_source[exports[0]].taken == "2024-01-01 00:00:00"
    assert by_source[exports[1]].taken == "1970-01-01 00:00:01"
    assert snapshot(tmp_path) == before


def test_split_parts(tmp_path):
    a = archive(tmp_path / "a.zip", {"album/x.mp4": b"video"})
    b = archive(tmp_path / "b.zip", {"album/x.mp4.json": payload("x.mp4")})
    assert collect(a, b).counts == {"Missing": 1}
    report = collect(a, b, split=True)
    assert report.counts == {"Matched": 1}
    assert str(b) in report.items[0].metadata.path
    c = archive(tmp_path / "c.zip", {"album/x.mp4": b"video2"})
    assert collect(a, b, c, split=True).counts == {"Ambiguous": 2}


@pytest.mark.parametrize("media,sidecar,title", [
    ("cat(1).jpg", "cat.jpg(1).json", "cat.jpg"),
    ("cat(2).jpg", "cat.jpg.supplemental-metadata(2).json", "cat.jpg"),
    ("cat.jpg", "CAT.JPG.supplem.JSON", "cat.jpg"),
    ("a longer title.jpg", "a longer tit.json", "a longer title.jpg"),
    ("café.jpg", "cafe\u0301.jpg.json", "café.jpg"),
])
def test_names(tmp_path, media, sidecar, title):
    (tmp_path / media).touch()
    (tmp_path / sidecar).write_text(payload(title, "-1"))
    item, = collect(tmp_path).items
    assert item.metadata.taken == "1969-12-31 23:59:59"


def test_conflicts_and_issues(tmp_path):
    z = archive(tmp_path / "issues.zip", {
        "a.jpg": b"", "a.jpg.json": payload("a.jpg"),
        "a.jpg.supplemental-metadata.json": payload("a.jpg", "123"),
        "b.jpg": b"", "b.jpg.json": payload("a.jpg"),
        "c.jpg": b"", "other/c.jpg.json": payload("c.jpg"),
        "c.jpg.json": b"{", "big.json": b"x" * (MAX_JSON + 1),
        "../escape.jpg": b"", "/absolute.jpg": b"", "C:/path.jpg": b"",
        "d.jpg": b"", "d.jpg.json": payload("d.jpg", "n/a"),
    })
    report = collect(z)
    assert report.counts == {"Ambiguous": 2, "Missing": 1, "Matched": 1}
    assert report.skipped == 5
    assert len(report.issues) == 6
    assert not any(i.metadata for i in report.items if i.status != "Matched")
    item = next(i for i in report.items if i.metadata)
    assert not item.metadata.taken
    assert item.metadata.created == "1970-01-01 00:00:00"


def test_cancel_and_overlap(exports):
    with pytest.raises(Cancelled):
        import_takeouts(exports, lambda: True, lambda n: None)
    with pytest.raises(ValueError, match="overlapping"):
        collect(exports[0], exports[0] / "Takeout")


def test_import_ui(exports, tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    db = tmp_path / "history.db"
    window = Window(db)
    window.show()
    window.nav.button(3).click()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a: str(exports[0]))
    monkeypatch.setattr(QFileDialog, "getOpenFileNames",
                        lambda *a, **kw: ([str(exports[1])], ""))
    window.add_folder.click()
    window.add_zips.click()
    window.add_folder.click()
    assert window.sources.count() == 2
    window.run_import.click()
    wait_scan(app, window)
    assert window.pages.currentIndex() == 1
    assert window.model.rowCount() == 3
    assert window.model.index(0, 4).data() == "2024-01-01 00:00:00"
    assert window.model.index(0, 3).data() == "Matched"
    window.table.selectRow(0)
    assert "private note" in window.details.toPlainText()
    window.metadata_filter.setCurrentText("Missing")
    assert window.model.rowCount() == 1
    assert not window.details.toPlainText()
    assert window.records.rowCount() == 1
    assert b"same.JPG" not in db.read_bytes() and b"private note" not in db.read_bytes()
    bad = tmp_path / "broken.zip"
    bad.write_bytes(b"wrong")
    window.add_sources([bad])
    window.run_import.click()
    wait_scan(app, window)
    assert "Cannot open ZIP" in window.status.text()
    assert len(window.model.items) == 3
    assert window.records.rowCount() == 1
    window.start_scan(exports[0])
    wait_scan(app, window)
    assert window.table.isColumnHidden(3)
    assert not window.table.isColumnHidden(5)
    assert window.model.rowCount() == 1
    window.close()
