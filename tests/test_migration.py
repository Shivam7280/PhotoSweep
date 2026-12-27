"""Multi-account Takeout migration using generated images, video and JSON only."""

import json
import os
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from photosweep.export import capture_ns, collection, verify
from photosweep.scanner import Media
from photosweep.timeline import Entry, Evidence, plan
from test_app import snapshot, wait_scan


def test_restoration_is_opt_in_and_requires_a_known_instant():
    date = datetime(2024, 1, 1, 1, 0, 0, 125000, tzinfo=timezone(timedelta(hours=1)))
    row = Entry(Media("image.png", "Photo", 10), [Evidence("Takeout capture", date)])
    assert capture_ns(row) == 1704067200125000000
    entries = plan([row])
    assert collection([], entries)[0].modified_ns is None
    assert collection([], entries, restore_times=True)[0].modified_ns == capture_ns(row)
    row.conflict = True
    assert capture_ns(row) is None
    row.choice = 0
    assert capture_ns(row) == 1704067200125000000
    row.choice = -1
    assert capture_ns(row) is None
    row.choice = None
    row.conflict = False
    for candidate in (Evidence("Filename", date), Evidence("Takeout capture", date.replace(tzinfo=None)),
                      Evidence("Filename", date, day_only=True)):
        row.evidence = [candidate]
        assert capture_ns(row) is None


def test_installed_migration_fixture(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import trial_data

    folder = tmp_path / "profile"
    trial_data.seed(folder)
    before = snapshot(folder)
    trial_data.exercise(folder, tmp_path / "outputs")
    assert snapshot(folder) == before


def test_two_account_desktop_migration(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication, QMessageBox
    from photosweep.window import Window

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import trial_data

    source = tmp_path / "zips"
    trial_data.make_archives(source)
    originals = snapshot(source)
    app = QApplication.instance() or QApplication([])
    window = Window(tmp_path / "history.sqlite3")
    window.show()
    try:
        window.takeout_action.click()
        assert window.pages.currentIndex() == 3
        window.add_sources(sorted(source.glob("*.zip")))
        assert window.split.isEnabled() and not window.split.isChecked()
        window.run_import.click()
        wait_scan(app, window)
        assert window.model.index(0, 5).data() in ("Account-A.zip", "Account-B.zip")
        window.next_step.click()
        assert window.pages.currentIndex() == 4
        window.review.run.click()
        wait_scan(app, window)
        group, = window.review.result.exact
        assert len(group) == 2 and group[0].source != group[1].source
        window.next_step.click()
        assert window.pages.currentIndex() == 5
        window.next_step.click()
        assert window.pages.currentIndex() == 6
        window.timeline.run.click()
        wait_scan(app, window, timeout=60)
        assert len(window.timeline.entries) == 5
        window.next_step.click()
        assert window.pages.currentIndex() == 7
        page = window.exports
        for name in ("one", "two"):
            out = tmp_path / name
            out.mkdir()
            page.add_account(out, "0.001")
        page.skip.click()
        assert len(page.model.excluded) == 1
        page.preview.click()
        assert page.run.isEnabled() and not page.restore_times.isChecked()
        page.restore_times.click()
        assert not page.run.isEnabled()
        page.preview.click()
        assert "4/4" in page.message.text()
        roots = [b.root for b in page.batches]
        assert not any(r.exists() for r in roots)
        confirmations = []

        def accept(dialog):
            confirmations.append(dialog.informativeText())
            return QMessageBox.Yes

        monkeypatch.setattr(QMessageBox, "exec", accept)
        page.run.click()
        details, = confirmations
        assert "\n\nSet the modification time of 4 of 4 copies" in details
        assert "Embedded metadata stays unchanged." in details
        wait_scan(app, window)
        assert "Exported and verified 4" in page.message.text(), page.message.text()
        assert len(page.model.assignments) == 4 and page.recheck.isEnabled()
        assert set(page.last_roots) == set(roots) and not page.run.isEnabled()
        page.recheck.click()
        wait_scan(app, window)
        assert "Verified 4 files against 2 manifests" in page.message.text()
        assert sum(verify(r, lambda: False, lambda _: None) for r in roots) == 4
        exported = {}
        for root in roots:
            lines = (root / "manifest.jsonl").read_text().splitlines()
            for record in map(json.loads, lines[1:]):
                path = root / "Media" / record["path"]
                assert path.stat().st_mtime_ns == record["modified_ns"]
                exported[record["path"]] = datetime.fromtimestamp(path.stat().st_mtime, UTC).date().isoformat()
        assert len(exported) == 4
        assert exported["2023/01/clip.mp4"] == "2023-01-01"
        assert exported["2024/01/photo.png"] == "2024-01-01"
        assert exported["2024/01/photo (2).png"] == "2024-01-02"
        assert "2020-01-01" in exported.values()
        os.utime(path, (1_500_000_000, 1_500_000_000))
        with pytest.raises(ValueError, match="Modification time mismatch"):
            verify(root, lambda: False, lambda _: None)
        page.recheck.click()
        wait_scan(app, window)
        assert "Modification time mismatch" in page.message.text()
        assert snapshot(source) == originals
    finally:
        window.close()



def test_date_safe_duplicate_review():
    from dataclasses import replace

    from photosweep.export import redundant_copies
    from photosweep.takeout import Imported, Metadata
    from photosweep.timeline import reconcile

    meta = Metadata("x.json", "x.png", "2020-01-01 00:00:00", "", "")
    a = Imported("one/x.png", "Photo", 100, Path("one"), "Missing", None)
    b = Imported("two/x.png", "Photo", 100, Path("two"), "Matched", meta)
    c = replace(b, path="three/x.png", metadata=replace(meta, taken="2022-12-12 00:00:00"))
    rows = [reconcile(m, {}, "", []) for m in (a, b, c)]
    for entries in ([], rows):
        assert redundant_copies([(a, b)], set(), entries) == ({a}, 0)
        assert redundant_copies([(a, b)], {b}, entries) == (set(), 0)
        assert redundant_copies([(a, b, c)], set(), entries) == (set(), 1)
        assert redundant_copies([(a, replace(b, status="Ambiguous"))], set(), entries) == (set(), 1)
    rows[1].conflict = True
    assert redundant_copies([(a, b)], set(), rows) == (set(), 1)
    rows[1].choice = -1
    assert redundant_copies([(a, b)], set(), rows) == (set(), 1)


def test_revision_resets_only_automatic_exclusions(tmp_path):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    from photosweep.analysis import Results
    from photosweep.window import Window

    app = QApplication.instance() or QApplication([])
    w = Window(tmp_path / "history.sqlite3")
    try:
        group = tuple(Media(f"{i}.png", "Photo", 100) for i in range(3))
        w.review.display(Results(exact=[group]))
        page = w.exports
        page.reset(group, (tmp_path,))
        page.sync()
        page.model.setData(page.model.index(2, 0), Qt.Unchecked, Qt.CheckStateRole)
        page.skip.click()
        assert page.model.excluded == set(group[1:])
        assert page.model.automatic == {group[1]}
        w.timeline.display([Entry(m) for m in group])
        page.sync()
        assert page.model.excluded == {group[2]}
        assert not page.model.automatic
    finally:
        w.close()
        app.processEvents()


def test_single_file_messages(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from photosweep import export_view

    batch = SimpleNamespace(files=[object()])
    monkeypatch.setattr(export_view, "export", lambda *args: [tmp_path])
    worker = export_view.ExportWorker([batch])
    worker.run()
    assert worker.result == "Exported and verified 1 file in 1 account folder."
    monkeypatch.setattr(export_view, "verify", lambda *args: 1)
    worker = export_view.ExportWorker(verify_root=tmp_path)
    worker.run()
    assert worker.result == "Verified 1 file against the manifest."
    assert export_view.file_count(0) == "0 files"
    assert export_view.file_count(2000) == "2,000 files"
