import json
import os
import shutil
from dataclasses import replace
from zipfile import ZipFile, ZIP_DEFLATED

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from photosweep import export as engine
from photosweep.export import Account, collection, distribute, export, staging, verify
from photosweep.scanner import Cancelled
from photosweep.takeout import import_takeouts
from photosweep.timeline import plan, reconcile
from test_app import snapshot, wait_scan
from test_timeline import jpeg


def check():
    pass


def progress(text):
    pass


@pytest.fixture
def source(tmp_path):
    folder = tmp_path / "source"
    folder.mkdir()
    (folder / "same.jpg").write_bytes(jpeg())
    (folder / "small.mp4").write_bytes(b"test video")
    z = tmp_path / "part.zip"
    with ZipFile(z, "w", ZIP_DEFLATED) as archive:
        archive.writestr("Album/same.jpg", jpeg())
        archive.writestr("Album/same.jpg.json", json.dumps({
            "title": "same.jpg", "photoTakenTime": {"timestamp": "1704067200"}}))
    return folder, z


def inventory(source):
    return import_takeouts(source, lambda: False, progress).items


@pytest.fixture
def accounts(tmp_path):
    folders = [tmp_path / "one", tmp_path / "two"]
    for folder in folders:
        folder.mkdir()
    return [Account("First", folders[0], 10000), Account("Second", folders[1], 10000)]


def test_end_to_end(source, accounts):
    before = snapshot(source[0]), source[1].read_bytes(), source[1].stat().st_mtime_ns
    items = inventory(source)
    rows = plan([reconcile(m, {}, "", []) for m in items])
    batches = distribute(collection(items, rows), accounts)
    roots = export(batches, source, check, progress)
    assert len(roots) == 2
    assert sum(verify(root, check, progress) for root in roots) == 3
    assert all(0 < b.size <= b.account.capacity for b in batches)
    copies = [p for root in roots for p in (root / "Media").rglob("*") if p.is_file()]
    assert sorted(p.read_bytes() for p in copies) == sorted([jpeg(), jpeg(), b"test video"])
    assert any("2024/01/same.jpg" in path.as_posix() for path in copies)
    for root in roots:
        manifest = (root / "manifest.jsonl").read_text()
        assert str(source[0]) not in manifest and "part.zip" not in manifest
    assert before == (snapshot(source[0]), source[1].read_bytes(), source[1].stat().st_mtime_ns)
    victim = copies[0]
    victim.write_bytes(b"x" * victim.stat().st_size)
    with pytest.raises(ValueError, match="Checksum mismatch"):
        verify(roots[0], check, progress)
    with pytest.raises(FileExistsError):
        export(batches, source, check, progress)


def test_collision_and_quotas(source, accounts):
    items = inventory(source)
    files = collection(items, [])
    assert {f.relative for f in files} == {"same.jpg", "same (2).jpg", "small.mp4"}
    with pytest.raises(ValueError, match="Total capacity"):
        distribute(files, [replace(a, capacity=1) for a in accounts])
    with pytest.raises(ValueError, match="whole-file"):
        distribute([max(files, key=lambda f: f.item.size)],
                   [replace(a, capacity=len(jpeg()) - 1) for a in accounts])
    with pytest.raises(ValueError, match="distinct"):
        distribute(files, [accounts[0], accounts[0]])
    with pytest.raises(ValueError, match="outside"):
        export(distribute(files, [Account("Bad", source[0], 10000)]), source, check, progress)
    assert not list(source[0].glob("PhotoSweep*"))


def test_no_disk_space(source, accounts, monkeypatch):
    batches = distribute(collection(inventory(source), []), accounts)
    disk = shutil.disk_usage(accounts[0].folder)
    monkeypatch.setattr(engine.shutil, "disk_usage", lambda p: disk._replace(free=0))
    with pytest.raises(ValueError, match="disk space"):
        export(batches, source, check, progress)
    assert all(not b.root.exists() and not staging(b).exists() for b in batches)


def test_cancel_and_corruption_before_publish(source, accounts, monkeypatch):
    batches = distribute(collection(inventory(source), []), accounts)
    state = []

    def stop():
        if state:
            raise Cancelled

    with pytest.raises(Cancelled):
        export(batches, source, stop, state.append)
    assert not any(b.root.exists() for b in batches)
    assert staging(batches[0]).exists()
    original = engine.copy_file

    def damage(reader, item, target, check, **options):
        checksum = original(reader, item, target, check, **options)
        target.write_bytes(b"z" * item.size)
        return checksum

    monkeypatch.setattr(engine, "copy_file", damage)
    batches = distribute(collection(inventory(source), []), accounts)
    with pytest.raises(ValueError, match="Checksum mismatch"):
        export(batches, source, check, progress)
    assert not any(b.root.exists() for b in batches)


@pytest.mark.parametrize("which", [0, 1])
def test_changed_input(source, accounts, which):
    batches = distribute(collection(inventory(source), []), accounts)
    target = source[0] / "same.jpg" if which == 0 else source[1]
    stamp = target.stat().st_mtime_ns + 10_000_000_000
    os.utime(target, ns=(stamp, stamp))
    with pytest.raises(ValueError, match="changed since inventory"):
        export(batches, source, check, progress)
    assert not any(b.root.exists() for b in batches)


@pytest.mark.parametrize("bad", ["../x.jpg", "2025/../x.jpg", "C:/outside.jpg",
                                 "/x.jpg", "a\\b.jpg", "CON.jpg", "file.jpg:alternate.jpg"])
def test_unsafe_paths(bad):
    with pytest.raises(ValueError):
        engine.validate_relative(bad)


def test_destination_junction(tmp_path, accounts, source):
    link = tmp_path / "link"
    try:
        link.symlink_to(source[0], target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        import _winapi
        try:
            _winapi.CreateJunction(str(source[0]), str(link))
        except PermissionError:
            pytest.skip("Cannot create a junction")
    batches = distribute(collection(inventory(source), []), [replace(accounts[0], folder=link)])
    with pytest.raises(ValueError, match="Linked"):
        export(batches, source, check, progress)


def test_export_desktop(source, accounts, tmp_path, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
    from photosweep.window import Window

    app = QApplication.instance() or QApplication([])
    window = Window(tmp_path / "history.db")
    window.show()
    window.add_sources(source)
    window.run_import.click()
    wait_scan(app, window)
    window.nav.button(4).click()
    window.review.mode.setCurrentIndex(3)
    window.review.run.click()
    wait_scan(app, window)
    window.nav.button(7).click()
    page = window.exports
    for account in accounts:
        page.add_account(account.folder, "0.001")
    page.skip.click()
    assert len(page.model.excluded) == 1
    page.preview.click()
    assert page.run.isEnabled()
    index = page.model.index(0, 0)
    page.model.setData(index, Qt.Unchecked, Qt.CheckStateRole)
    assert not page.run.isEnabled()
    page.include_all()
    page.preview.click()
    roots = [batch.root for batch in page.batches]
    monkeypatch.setattr(QMessageBox, "exec", lambda dialog: QMessageBox.Cancel)
    page.run.click()
    assert not any(p.exists() for p in roots)
    monkeypatch.setattr(QMessageBox, "exec", lambda dialog: QMessageBox.Yes)
    page.run.click()
    wait_scan(app, window)
    assert "Exported and verified 3" in page.message.text(), page.message.text()
    assert all(p.is_dir() for p in roots)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(roots[0]))
    page.verify_folder()
    wait_scan(app, window)
    assert "against the manifest" in page.message.text()
    assert window.records.rowCount() == 1
    window.close()

def test_unlisted_and_missing_media(source, accounts):
    batch, = distribute(collection(inventory(source), []), accounts[:1])
    root, = export([batch], source, check, progress)
    extra = root / "Media" / "new.jpg"
    extra.write_bytes(b"unexpected")
    with pytest.raises(ValueError, match="Unexpected file"):
        verify(root, check, progress)
    original = root / "Media" / batch.files[0].relative
    original.rename(root / "moved.jpg")
    with pytest.raises(FileNotFoundError):
        verify(root, check, progress)


def test_truncated_manifest(source, accounts):
    batch, = distribute(collection(inventory(source), []), accounts[:1])
    root, = export([batch], source, check, progress)
    manifest = root / "manifest.jsonl"
    lines = manifest.read_text().splitlines()
    manifest.write_text("\n".join(lines[:-1]))
    with pytest.raises(ValueError, match="Incomplete manifest"):
        verify(root, check, progress)
