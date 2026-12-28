"""Synthetic regression cases for camera clocks, OCR and optional copy repairs."""
import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from zoneinfo import ZoneInfo

import av
import numpy as np
import pytest
from PIL import Image

from photosweep import metadata
from photosweep.detection import predict
from photosweep.export import Account, capture_ns, collection, distribute, export, verify
from photosweep.features import TextStats
from photosweep.scanner import Media
from photosweep.takeout import import_takeouts
from photosweep.timeline import localize, plan, reconcile, recover

INDIA = ZoneInfo("Asia/Kolkata")


def idle(*args):
    return False


def test_camera_clock_and_utc_cross_midnight():
    item = Media("20240302_000004.mp4", "Video", 12)
    fields = [{"creation_time": "2024-03-01T18:30:15Z"}]
    entry = reconcile(item, fields, "PyAV", [], INDIA)
    assert entry.status == "Dated" and not entry.conflict
    assert entry.selected.display() == "2024-03-01 18:30:15Z"
    assert entry.displayed().display() == "2024-03-02 00:00:15+05:30"
    assert capture_ns(entry) == int(datetime(2024, 3, 1, 18, 30, 15, tzinfo=UTC).timestamp()) * 10**9
    for utc, day in [(True, "01"), (False, "02"), (True, "01")]:
        plan([entry], 1, utc)
        assert entry.destination.startswith("2024/03/" + day)
        assert collection([], [entry], utc)[0].date == entry.displayed(utc).display()
    assert reconcile(item, fields, "PyAV", []).conflict
    assert reconcile(item, fields, "PyAV", [], ZoneInfo("Europe/London")).conflict


def test_zone_does_not_shift_existing_offsets_twice():
    item = Media("20240601_101500.jpg", "Photo", 1)
    fields = {"DateTimeOriginal": "2024:06:01 10:15:00", "OffsetTimeOriginal": "+05:30"}
    known = reconcile(item, fields, "ExifTool", [], INDIA)
    assert not known.conflict and known.displayed(True).display() == "2024-06-01 04:45:00Z"
    fields.pop("OffsetTimeOriginal")
    local = reconcile(item, fields, "Pillow", [], INDIA)
    assert capture_ns(local) == capture_ns(known)
    assert localize(known.selected.date, ZoneInfo("Asia/Tokyo")) is known.selected.date


@pytest.mark.parametrize("stamp", ["2024-11-03T01:30:00", "2024-03-10T02:30:00"])
def test_dst_overlap_and_gap_never_invent_an_instant(stamp):
    item = Media("plain.jpg", "Photo", 1)
    entry = reconcile(item, {"DateTimeOriginal": stamp}, "Pillow", [], ZoneInfo("America/New_York"))
    assert entry.conflict and entry.selected.date.tzinfo is None
    assert capture_ns(entry) is None
    entry.choice = 0
    assert capture_ns(entry) is None


def test_filenames_do_not_silence_true_conflicts():
    entry = reconcile(Media("20240601_120000.mov", "Video", 1),
                      [{"creation_time": "2024-06-01T06:30:05Z"},
                       {"creation_time": "2024-07-01T06:30:05Z"}], "PyAV", [], INDIA)
    assert entry.conflict and capture_ns(entry) is None
    assert not collection([], plan([entry]), embed_dates=True)[0].embed


@pytest.mark.parametrize("kind", ["concert", "poster", "crowd"])
def test_textured_personal_photo_rejects_document_score(kind):
    class Model:
        def run(self, *args):
            return [np.array([[0.10, 0.07, 0.83]])]

    rng = np.random.default_rng(4)
    rgb = rng.integers(0, 255, (450, 800, 3), dtype=np.uint8)
    if kind == "concert":
        rgb[:300] //= 4
    if kind == "poster":
        rgb[:, 200:400, :] = (255, 0, 0)
    tags, _ = predict(Model(), rgb, (4000, 2252), kind + ".jpg", TextStats(29, 0, 0))
    assert "Document" not in tags


def test_seekable_large_video_first(monkeypatch):
    from contextlib import nullcontext

    class FromStream:
        def open(self, item):
            return nullcontext(BytesIO(b"only a sample"))

    def read(stream, binary, check):
        assert binary is None
        return [{"creation_time": "2024-01-01T00:00:00Z"}]

    monkeypatch.setattr(metadata, "video_fields", read)
    notes = []
    item = Media("clip.mp4", "Video", metadata.HEADER_LIMIT + 1)
    _, tool = metadata.embedded(FromStream(), item, {"Video": "ffprobe"}, idle, notes)
    assert not notes and tool == "PyAV"


def pair(folder, ext):
    from tools.trial_data import make_archives

    make_archives(folder)
    with ZipFile(folder / "Account-B.zip") as archive:
        movie = archive.read("Takeout/Google Photos/Album/clip.mp4")
    jpeg = BytesIO()
    Image.new("RGB", (640, 480), "blue").save(jpeg, "JPEG")
    files = {"one.jpg": jpeg.getvalue(), "two." + ext: movie}
    source = folder / "pair.zip"
    with ZipFile(source, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
            archive.writestr(name + ".json", json.dumps(
                {"title": name, "photoTakenTime": {"timestamp": "1704067200"}}))
    return source, files


@pytest.mark.parametrize("ext", ["mp4", "mov", "m4v"])
def test_opt_in_copy_repairs_preserve_video_payload_and_jpeg(tmp_path, ext):
    source, originals = pair(tmp_path / "sources", ext)
    before = source.read_bytes(), source.stat().st_mtime_ns
    items = import_takeouts([source], idle, idle).items
    entries = plan(recover(items, idle, idle, INDIA))
    assert len(entries) == 2
    target = tmp_path / "dest"
    target.mkdir()
    account = Account("A", target, 10_000_000)
    for repair in (False, True):
        files = collection(items, entries, restore_times=True, embed_dates=repair)
        batches = distribute(files, [account])
        root, = export(batches, [source], idle, idle)
        assert verify(root, idle, idle) == 2
        records = (root / "manifest.jsonl").read_text().splitlines()[1:]
        for rec in map(json.loads, records):
            path = root / "Media" / rec["path"]
            old = originals[path.name]
            new = path.read_bytes()
            assert rec["sha256"] == sha256(new).hexdigest()
            if not repair:
                assert old == new and "capture" not in rec
                continue
            assert rec["capture"] == "added"
            assert rec["source_sha256"] == sha256(old).hexdigest()
            if path.suffix == ".jpg":
                assert old[old.index(b"\xff\xda"):] == new[new.index(b"\xff\xda"):]
                with Image.open(path) as photo:
                    exif = photo.getexif().get_ifd(0x8769)
                    assert exif[36867] == "2024:01:01 05:30:00"
                    assert exif[36881] == "+05:30"
            else:
                def packets(data):
                    with av.open(BytesIO(data)) as video:
                        return [bytes(p) for p in video.demux()]
                assert packets(old) == packets(new)
                with av.open(str(path)) as video:
                    assert video.metadata["creation_time"].startswith("2024-01-01T00:00:00")
    assert (source.read_bytes(), source.stat().st_mtime_ns) == before


def test_existing_exif_unchanged_and_quota_reserved(tmp_path):
    from photosweep.capture import patches

    exif = Image.Exif()
    exif[274] = 6
    buffer = BytesIO()
    Image.new("RGB", (640, 480), "blue").save(buffer, "JPEG", exif=exif)
    buffer.seek(0)
    stamp = datetime(2024, 1, 1, tzinfo=UTC)
    item = Media("one.jpg", "Photo", len(buffer.getvalue()))
    assert not patches(buffer, item, stamp, idle)
    row = reconcile(item, {"DateTimeOriginal": "2024-01-01T00:00:00Z"}, "Pillow", [])
    files = collection([], plan([row]), embed_dates=True)
    with pytest.raises(ValueError, match="capacity"):
        distribute(files, [Account("A", tmp_path, item.size)])
