"""Read-only Takeout collection and conservative, directory-scoped matching."""

import json
import re
import stat
import unicodedata
import zipfile
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath

from .scanner import KINDS, Cancelled, Inventory, Media, linked, scan

MAX_JSON = 2 * 1024 * 1024
SUFFIX = ".supplemental-metadata"


@dataclass(frozen=True, slots=True)
class Metadata:
    path: str
    title: str
    taken: str
    created: str
    description: str


@dataclass(frozen=True, slots=True)
class Imported(Media):
    source: Path
    status: str
    metadata: Metadata | None


@dataclass(slots=True)
class Report(Inventory):
    sources: tuple[Path, ...]
    counts: Counter
    issues: list[str]


def key(name):
    return unicodedata.normalize("NFC", name).casefold()


def timestamp(field):
    if isinstance(field, dict):
        raw = field.get("timestamp")
        if type(raw) in (str, int) and re.fullmatch(r"-?[0-9]{1,12}", str(raw)):
            try:
                return (datetime(1970, 1, 1, tzinfo=UTC) + timedelta(seconds=int(raw))).strftime("%Y-%m-%d %H:%M:%S")
            except (ValueError, OSError, OverflowError):
                pass
    return ""


def parse(path, data):
    if len(data) > MAX_JSON:
        raise ValueError("Oversized JSON")
    obj = json.loads(data.decode("utf-8-sig"))
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object")
    title = obj.get("title", "")
    description = obj.get("description", "")
    if not isinstance(title, str) or not isinstance(description, str):
        raise ValueError("Invalid metadata fields")
    return Metadata(path, title, timestamp(obj.get("photoTakenTime")),
                    timestamp(obj.get("creationTime")), description)


def media_name(filename):
    """Undo supplemental suffix truncation and relocated duplicate counters."""
    stem = key(filename)[:-5]
    match = re.search(r"\(\d+\)$", stem)
    if match:
        stem = stem[:match.start()]
    base, dot, suffix = stem.rpartition(".")
    if dot and suffix and SUFFIX.startswith("." + suffix):
        stem = base
    if match:
        base, dot, ext = stem.rpartition(".")
        if dot:
            stem = base + match.group() + "." + ext
    return stem


def match_folder(media, sidecars, issues, check):
    names = defaultdict(list)
    for index, (item, source) in enumerate(media):
        check()
        names[key(Path(item.path).name)].append(index)
    claims = defaultdict(list)
    conflicts = set()
    for meta in sidecars:
        check()
        name = media_name(Path(meta.path).name)
        title = key(meta.title)
        candidates = names.get(name)
        if candidates and title and title != name:
            original = re.sub(r"\(\d+\)(?=\.[^.]+$)", "", name)
            if title != original:
                conflicts.update(candidates)
                issues.append(f"Conflicting title · {meta.path}")
                continue
        if not candidates and title and not re.search(r"\(\d+\)\.[^.]+$", name):
            candidates = names.get(title)
        if not candidates:
            issues.append(f"Unmatched JSON · {meta.path}")
        elif len(candidates) > 1:
            conflicts.update(candidates)
            issues.append(f"Multiple media candidates · {meta.path}")
        else:
            claims[candidates[0]].append(meta)

    for index, (item, source) in enumerate(media):
        check()
        options = claims.get(index, [])
        if index in conflicts or len(options) > 1:
            status = "Ambiguous"
            issues.extend(f"Ambiguous JSON · {m.path}" for m in options)
        else:
            status = "Matched" if options else "Missing"
        yield Imported(item.path, item.kind, item.size, source, status,
                       options[0] if status == "Matched" else None, zip_offset=item.zip_offset,
                       modified_ns=item.modified_ns)


def import_takeouts(paths, cancelled, progress, *, split=False):
    sources = tuple(dict.fromkeys(Path(p).absolute() for p in paths))
    if not sources:
        raise ValueError("Choose at least one export.")
    media = defaultdict(list)
    sidecars = defaultdict(list)
    issues = []
    skipped = total = 0

    def check():
        if cancelled():
            raise Cancelled

    def directory(relative):
        return (None if split else source, key(relative.parent.as_posix()))

    def add_json(relative, path, read):
        nonlocal skipped
        check()
        try:
            meta = parse(path, read())
        except (ValueError, OSError, RuntimeError, zipfile.BadZipFile, EOFError, zlib.error):
            skipped += 1
            issues.append(f"Invalid, unreadable or oversized JSON · {path}")
            return
        if relative.name.casefold() == "metadata.json" and not meta.taken:
            return
        if not (meta.title or meta.taken or meta.created or meta.description):
            issues.append(f"No usable metadata · {path}")
            return
        sidecars[directory(relative)].append(meta)

    def add_media(relative, item):
        nonlocal total
        media[directory(relative)].append((item, source))
        total += 1
        if total % 250 == 0:
            progress(total)

    def folder_json(path):
        def read():
            with path.open("rb") as stream:
                return stream.read(MAX_JSON + 1)
        add_json(path.relative_to(source), str(path), read)

    for source in sources:
        check()
        if any(linked(parent.lstat()) for parent in source.parents):
            raise ValueError("Choose a source outside linked folders.")
        info = source.lstat()
        if linked(info):
            raise ValueError("Choose a regular folder or ZIP, not a link.")
        if stat.S_ISDIR(info.st_mode):
            if any(other != source and source in other.parents for other in sources):
                raise ValueError("Remove overlapping sources and import again.")
            result = scan(source, cancelled, lambda n: progress(total + n), on_json=folder_json)
            skipped += result.skipped
            for item in result.items:
                check()
                media[directory(Path(item.path).relative_to(source))].append((item, source))
            total += len(result.items)
        elif stat.S_ISREG(info.st_mode) and source.suffix.lower() == ".zip":
            try:
                with zipfile.ZipFile(source) as archive:
                    for entry in archive.infolist():
                        check()
                        raw = entry.filename
                        if entry.is_dir():
                            continue
                        if (raw.startswith("/") or "\\" in raw or ":" in raw
                                or any(part in ("", ".", "..") for part in raw.split("/"))
                                or stat.S_ISLNK(entry.external_attr >> 16)):
                            skipped += 1
                            continue
                        relative = PurePosixPath(raw)
                        path = f"{source}!/{raw}"
                        ext = relative.suffix.lower()
                        if ext in KINDS:
                            add_media(relative, Media(path, KINDS[ext], entry.file_size, zip_offset=entry.header_offset,
                                                      modified_ns=info.st_mtime_ns))
                        elif ext == ".json":
                            def read(entry=entry):
                                with archive.open(entry) as stream:
                                    return stream.read(MAX_JSON + 1)
                            add_json(relative, path, read)
            except zipfile.BadZipFile as exc:
                raise ValueError(f"Cannot open ZIP file {source.name}.") from exc
        else:
            raise ValueError("Choose extracted folders or ZIP files.")

    items = []
    for group, files in media.items():
        check()
        items.extend(match_folder(files, sidecars.pop(group, []), issues, check))
    for remaining in sidecars.values():
        for meta in remaining:
            check()
            issues.append(f"Unmatched JSON · {meta.path}")
    check()
    return Report(sources[0], items, skipped, sources, Counter(i.status for i in items), issues)
