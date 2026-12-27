import os
import time


import pytest
from PIL import Image

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from photosweep.history import History
from photosweep.scanner import Cancelled, scan
from photosweep.window import Window


@pytest.fixture
def media(tmp_path):
    root = tmp_path / "private-album"
    folder = root / "nested"
    folder.mkdir(parents=True)
    Image.new("RGB", (5, 8)).save(folder / "test.JPG")
    (root / "clip.Mp4").write_bytes(b"fixture")
    (folder / "test.JPG.json").write_text("{}")
    return root


def snapshot(root):
    return {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}


def test_read_only(media):
    before = snapshot(media)
    result = scan(media, lambda: False, lambda count: None)
    assert result.summary() == (1, 1, sum(len(data) for data, _ in before.values()) - 2)
    assert snapshot(media) == before
    assert result.skipped == 0


def test_cancel(media):
    with pytest.raises(Cancelled):
        scan(media, lambda: True, lambda count: None)


def test_links(media):
    link = media / "loop"
    try:
        link.symlink_to(media, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        import _winapi
        try:
            _winapi.CreateJunction(str(media), str(link))
        except PermissionError:
            pytest.skip("Filesystem denies both symlinks and junctions")
    result = scan(media, lambda: False, lambda count: None)
    assert result.skipped == 1
    with pytest.raises(ValueError, match="links and junctions"):
        scan(link / "nested", lambda: False, lambda count: None)
    assert len(result.items) == 2
    with pytest.raises(ValueError):
        scan(link, lambda: False, lambda count: None)


def test_history(tmp_path):
    file = tmp_path / "db"
    History(file).record((2, 3, 500), 7)
    history = History(file)
    assert history.recent()[0][1:] == (2, 3, 500, 7)
    history.clear()
    assert history.recent() == []


def wait_scan(app, window, timeout=10):
    deadline = time.monotonic() + timeout
    while window.worker and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.005)
    assert window.worker is None


def test_desktop(tmp_path, media, monkeypatch):
    app = QApplication.instance() or QApplication([])
    db = tmp_path / "history.sqlite3"
    window = Window(db)
    window.show()
    app.processEvents()
    assert window.isVisible()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(media))
    window.choose.click()
    wait_scan(app, window)
    assert [v.text() for v in window.values[:3]] == ["2", "1", "1"]
    window.browse.click()
    assert window.pages.currentIndex() == 1
    window.search.setText("nested")
    assert window.model.rowCount() == 1
    window.kind.setCurrentText("Video")
    assert window.model.rowCount() == 0
    window.search.clear()
    assert window.model.rowCount() == 1
    assert window.model.index(0, 0).data() == "clip.Mp4"
    window.start_scan(tmp_path / "missing")
    wait_scan(app, window)
    assert "Could not scan" in window.status.text()
    assert len(window.model.items) == 2
    window.nav.button(2).click()
    assert window.records.rowCount() == 1
    assert media.name.encode() not in db.read_bytes()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.Yes)
    window.clear.click()
    assert window.records.rowCount() == 0
    window.close()



def test_empty_folder(tmp_path):
    result = scan(tmp_path, lambda: False, lambda count: None)
    assert result.summary() == (0, 0, 0)


def test_progress_and_cancellation(tmp_path):
    for i in range(251):
        (tmp_path / f"{i}.png").touch()
    updates = []
    with pytest.raises(Cancelled):
        scan(tmp_path, lambda: bool(updates), updates.append)
    assert updates == [250]
