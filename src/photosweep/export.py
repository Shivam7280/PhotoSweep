"""Quota planning, exclusive local copies and independent destination verification."""

import hashlib
import json
import os
import re
import shutil
import stat
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .capture import JPEG, JPEG_ALLOWANCE, MOVIE, embedded_matches, patches
from .content import BLOCK, Reader, digest, regular
from .scanner import KINDS, Media, linked
from .timeline import safe_name


@dataclass(frozen=True)
class Account:
    label: str
    folder: Path
    capacity: int


@dataclass(frozen=True, slots=True)
class File:
    item: Media
    relative: str
    date: str
    status: str
    modified_ns: int | None = None
    embed: datetime | None = None

    @property
    def reserved(self):
        extra = JPEG_ALLOWANCE if self.embed and Path(self.relative).suffix.lower() in JPEG else 0
        return self.item.size + extra


@dataclass(frozen=True)
class Batch:
    account: Account
    root: Path
    files: tuple[File, ...]

    @property
    def size(self):
        return sum(f.reserved for f in self.files)


def capture_ns(row):
    """Only restore an unambiguous instant. Never guess the user's time zone."""
    choice = row.selected
    if (not choice or choice.day_only or choice.date.tzinfo is None
            or row.status not in {"Dated", "Reviewed"}):
        return None
    elapsed = choice.date - datetime(1970, 1, 1, tzinfo=UTC)
    return ((elapsed.days * 86400 + elapsed.seconds) * 1_000_000 + elapsed.microseconds) * 1000


def redundant_copies(groups, excluded, entries):
    """Keep the best dated copy and leave inconsistent groups for manual review."""
    timeline = {entry.item: entry for entry in entries}
    skip = set()
    held = 0
    for group in groups:
        candidates = [item for item in group if item not in excluded]
        if len(candidates) < 2:
            continue
        dates = {}
        for item in candidates:
            if getattr(item, "status", "") == "Ambiguous":
                break
            meta = getattr(item, "metadata", None)
            row = timeline.get(item)
            if row and (row.status == "Conflict" or row.choice == -1):
                break
            dates[item] = meta.taken if meta and meta.taken else None
        else:
            chosen = {timeline[m].selected.date
                      for m in candidates if m in timeline and timeline[m].selected}
            known = set(dates.values()) - {None}
            if len(known) <= 1 and len(chosen) <= 1:
                keeper = max(candidates, key=lambda m: (
                    bool(dates[m]), bool(m in timeline and timeline[m].selected)))
                skip.update(m for m in candidates if m != keeper)
                continue
        held += 1
    return skip, held


def collection(items, entries, utc=False, *, restore_times=False, embed_dates=False):
    """Snapshot the Timeline choices. Without recovery, use a flat collection."""
    if entries:
        return [File(row.item, row.destination,
                     row.displayed(utc).display() if row.selected else "", row.status,
                     capture_ns(row) if restore_times else None,
                     row.displayed(utc).date if (embed_dates and capture_ns(row) is not None
                     and Path(row.destination).suffix.lower() in JPEG | MOVIE) else None)
                for row in sorted(entries, key=lambda r: (r.destination, r.item.path))]
    files = []
    used = set()
    counters = {}
    for item in sorted(items, key=lambda m: (m.path, m.zip_offset or 0)):
        name = Path(safe_name(item.path))
        stem, ext = name.stem[:100], name.suffix
        base = key(stem + ext)
        number = counters.get(base, 1)
        while True:
            suffix = "" if number == 1 else f" ({number})"
            target = f"{stem}{suffix}{ext}"
            number += 1
            if key(target) not in used:
                break
        counters[base] = number
        used.add(key(target))
        files.append(File(item, target, "", "Unchecked"))
    return files


def key(value):
    return unicodedata.normalize("NFC", value).casefold()


def distribute(files, accounts):
    if not accounts or not files:
        raise ValueError("Select files and add at least one account.")
    if any(a.capacity <= 0 or not a.label.strip() for a in accounts):
        raise ValueError("Each account needs a label and a positive available capacity.")
    if len({key(a.label.strip()) for a in accounts}) != len(accounts):
        raise ValueError("Choose distinct account labels.")
    if sum(f.reserved for f in files) > sum(a.capacity for a in accounts):
        raise ValueError("Total capacity is too small. Add space or exclude files.")
    # Try balanced placement first. Best-fit can resolve some fragmented allocations.
    ordered = sorted(files, key=lambda f: -f.reserved)
    for balanced in (True, False):
        left = [a.capacity for a in accounts]
        groups = [[] for _ in accounts]
        for f in ordered:
            options = [i for i, remaining in enumerate(left) if remaining >= f.reserved]
            if not options:
                break
            if balanced:
                index = min(options, key=lambda i: (1 - left[i] / accounts[i].capacity,
                                                    len(groups[i]), -left[i]))
            else:
                index = min(options, key=lambda i: left[i])
            groups[index].append(f)
            left[index] -= f.reserved
        else:
            token = uuid4().hex[:10]
            return tuple(Batch(a, a.folder / f"PhotoSweep-{token}-{i+1:02}-{safe_name(a.label)[:32]}",
                               tuple(sorted(groups[i], key=lambda f: f.relative)))
                         for i, a in enumerate(accounts))
    raise ValueError("No whole-file allocation found. Increase an account's space or exclude files.")


def directory(path):
    if not path.is_absolute() or ".." in path.parts or path.drive.startswith("\\\\"):
        raise ValueError("Choose an absolute local directory.")
    for parent in (*reversed(path.parents), path):
        info = parent.lstat()
        if linked(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("Linked or invalid output folder.")


def validate_relative(value):
    parts = value.split("/")
    if (not 1 <= len(parts) <= 4 or any(not part or safe_name(part) != part for part in parts)
            or any(not re.fullmatch(r"[0-9]{2,4}|Undated", part) for part in parts[:-1])
            or Path(parts[-1]).suffix.lower() not in KINDS):
        raise ValueError("Unsafe media path in export.")
    return Path(*parts)


def preflight(batches, sources):
    required = Counter()
    volumes = {}
    seen = set()
    inputs = [s.resolve(strict=True) for s in sources]
    for batch in batches:
        if not batch.files:
            continue
        folder = batch.account.folder
        directory(folder)
        resolved = folder.resolve(strict=True)
        if any(resolved == root or root in resolved.parents for root in inputs):
            raise ValueError("Choose an output folder outside every input folder.")
        if batch.root.parent != folder or safe_name(batch.root.name) != batch.root.name:
            raise ValueError("Invalid export root.")
        if os.path.lexists(batch.root) or os.path.lexists(staging(batch)):
            raise FileExistsError("Output already exists. Build a new preview.")
        if batch.size > batch.account.capacity:
            raise ValueError("Account capacity exceeded.")
        names = set()
        for f in batch.files:
            validate_relative(f.relative)
            if key(f.relative) in names or f.item in seen:
                raise ValueError("Repeated media or conflicting output paths.")
            names.add(key(f.relative))
            seen.add(f.item)
        device = folder.stat().st_dev
        volumes[device] = folder
        required[device] += batch.size + 4096 * (len(batch.files) + 1)
    if not seen:
        raise ValueError("No media selected.")
    for device, folder in volumes.items():
        if shutil.disk_usage(folder).free < required[device]:
            raise ValueError(f"Insufficient free disk space at {folder}.")


def staging(batch):
    return batch.root.with_name(batch.root.name + ".incomplete")


def destination(root, relative):
    path = validate_relative(relative)
    parent = root
    for component in ["Media", *path.parts[:-1]]:
        parent = parent / component
        parent.mkdir(exist_ok=True)
        directory(parent)
    return parent / path.name


def set_copy_time(output, ns):
    """Use the already-open, exclusively created copy. Never reopen a path to write."""
    fd = output.fileno()
    if os.name == "nt":
        import ctypes
        import msvcrt
        from ctypes import wintypes

        # Windows FILETIME uses 100 ns intervals since 1601-01-01 UTC.
        ticks = ns // 100 + 116444736000000000
        if not 0 < ticks < 2**63:
            raise ValueError("Capture time outside the Windows file time range.")
        stamp = wintypes.FILETIME(ticks & 0xffffffff, ticks >> 32)
        set_time = ctypes.WinDLL("kernel32", use_last_error=True).SetFileTime
        pointer = ctypes.POINTER(wintypes.FILETIME)
        set_time.argtypes = (wintypes.HANDLE, pointer, pointer, pointer)
        set_time.restype = wintypes.BOOL
        if not set_time(msvcrt.get_osfhandle(fd), None, None, ctypes.byref(stamp)):
            raise ctypes.WinError(ctypes.get_last_error())
    else:
        os.utime(fd, ns=(os.fstat(fd).st_atime_ns, ns))


def copy_file(reader, item, target, check, *, modified_ns=None, embed=None, audit=None):
    expected = hashlib.sha256()
    original = hashlib.sha256()
    count = 0

    def emit(data):
        expected.update(data)
        output.write(data)

    with reader.open(item) as stream, target.open("xb") as output:
        changes = patches(stream, item, embed, check) if embed else []
        # The same streaming copy path handles ordinary files, JPEG insertions
        # and fixed-width movie fields. No source path is ever opened for writing.
        for offset, skip, replacement in [*changes, (item.size, 0, b"")]:
            if not count <= offset <= item.size - skip:
                raise ValueError("Invalid capture field")
            while count < offset:
                check()
                block = stream.read(min(BLOCK, offset - count))
                if not block:
                    raise ValueError("Short source read.")
                count += len(block)
                original.update(block)
                emit(block)
            if skip:
                field = stream.read(skip)
                if field != bytes(skip):
                    raise ValueError("Source metadata changed.")
                original.update(field)
                count += skip
            emit(replacement)
        if stream.read(1):
            raise ValueError("Source size changed.")
        output.flush()
        os.fsync(output.fileno())
        if modified_ns is not None:
            set_copy_time(output, modified_ns)
    if embed:
        regular(target)
        try:
            matches = embedded_matches(target, embed, check)
        except (ValueError, OSError):
            matches = False
        if changes and not matches:
            raise ValueError("New capture metadata failed independent verification.")
        if audit is not None:
            audit["capture"] = "added" if changes else "present" if matches else "unchanged-unverified"
            audit["source_sha256"] = original.hexdigest()
    return expected.hexdigest()


def check_contents(folder, listed, check):
    """Reject unexpected files and links without traversing them."""
    directory(folder)
    pending = [folder]
    count = 0
    while pending:
        current = pending.pop()
        directory(current)
        with os.scandir(current) as entries:
            for entry in entries:
                check()
                path = Path(entry.path)
                info = entry.stat(follow_symlinks=False)
                if linked(info):
                    raise ValueError("Unexpected link in exported media.")
                if stat.S_ISDIR(info.st_mode):
                    pending.append(path)
                elif stat.S_ISREG(info.st_mode) and key(path.relative_to(folder).as_posix()) in listed:
                    count += 1
                else:
                    raise ValueError(f"Unexpected file in exported media · {entry.name}")
    if count != len(listed):
        raise ValueError("Export file count differs from the manifest.")


def verify(root, check, progress, expected=None):
    """Reopen and hash every listed media file. Treat manifest paths as untrusted."""
    directory(root)
    manifest = root / "manifest.jsonl"
    regular(manifest)
    seen = set()
    with Reader() as reader, manifest.open("r", encoding="utf-8") as stream:
        header = json.loads(stream.readline())
        count = header.get("count")
        if header.get("format") != "PhotoSweep/1" or type(count) is not int or count <= 0:
            raise ValueError("Invalid PhotoSweep manifest.")
        for number, line in enumerate(stream, 1):
            check()
            record = json.loads(line)
            relative = record["path"]
            if expected is not None and expected.get(relative) != record:
                raise ValueError("Manifest differs from the source checksums.")
            path = root / "Media" / validate_relative(relative)
            if key(relative) in seen or number > count:
                raise ValueError("Unexpected manifest entry.")
            seen.add(key(relative))
            progress(f"Verifying {number:,} of {count:,} · {root.name}")
            if "modified_ns" in record:
                ns = record["modified_ns"]
                if type(ns) is not int or regular(path).st_mtime_ns != ns:
                    raise ValueError(f"Modification time mismatch · {relative}")
            item = Media(str(path), KINDS[path.suffix.lower()], record["bytes"])
            if record.get("capture") in ("added", "present"):
                date = datetime.fromisoformat(record["date"])
                if not date.tzinfo or not embedded_matches(path, date, check):
                    raise ValueError(f"Embedded capture mismatch · {relative}")
            if digest(reader, item, check).hex() != record["sha256"]:
                raise ValueError(f"Checksum mismatch · {relative}")
    if len(seen) != count or (expected is not None and len(expected) != count):
        raise ValueError("Incomplete manifest.")
    check_contents(root / "Media", seen, check)
    return count


def export(batches, sources, check, progress):
    check()
    preflight(batches, sources)
    active = [b for b in batches if b.files]
    with Reader() as reader:
        for batch in active:
            check()
            directory(batch.account.folder)
            stage = staging(batch)
            expected = {}
            stage.mkdir()
            directory(stage)
            with (stage / "manifest.jsonl").open("x", encoding="utf-8") as stream:
                count = len(batch.files)
                stream.write(json.dumps({"format": "PhotoSweep/1", "count": count}) + "\n")
                for number, f in enumerate(batch.files, 1):
                    check()
                    progress(f"Copying {number:,} of {count:,} · {batch.account.label}")
                    target = destination(stage, f.relative)
                    audit = {}
                    checksum = copy_file(reader, f.item, target, check, modified_ns=f.modified_ns,
                                         embed=f.embed, audit=audit)
                    record = {"path": f.relative, "bytes": regular(target).st_size, "sha256": checksum, **audit,
                              "date": f.date, "status": f.status}
                    if f.modified_ns is not None:
                        record["modified_ns"] = f.modified_ns
                    expected[f.relative] = record
                    stream.write(json.dumps(record) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            verify(stage, check, progress, expected)
    check()
    for batch in active:
        directory(staging(batch))
        if os.path.lexists(batch.root):
            raise FileExistsError("Output already exists. Verified staging folder retained.")
        staging(batch).rename(batch.root)
    return tuple(batch.root for batch in active)
