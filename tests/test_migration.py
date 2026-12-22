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
        window.add_sources(sorted(source.glob("*.zip")))
        window.run_import.click()
        wait_scan(app, window)
        window.nav.button(4).click()
        window.review.run.click()
        wait_scan(app, window)
        group, = window.review.result.exact
        assert len(group) == 2 and group[0].source != group[1].source
        window.nav.button(6).click()
        window.timeline.run.click()
        wait_scan(app, window, timeout=60)
        assert len(window.timeline.entries) == 5
        window.nav.button(7).click()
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
        assert snapshot(source) == originals
    finally:
        window.close()
