"""Reconcile date evidence and propose relative paths without writing files."""

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .content import Reader
from .metadata import embedded, locate
from .scanner import Cancelled, Media

LAYOUTS = ("%Y/%m", "%Y/%m/%d", "%Y")
DATE_NAME = re.compile(
    r"(?<!\d)((?:19|20)\d{2})[-_.]?(\d{2})[-_.]?(\d{2})"
    r"(?:[T _.-]?(\d{2})[:_.-]?(\d{2})[:_.-]?(\d{2}))?(?!\d)"
)


@dataclass(frozen=True, slots=True)
class Evidence:
    source: str
    date: datetime
    day_only: bool = False

    def display(self, utc=False):
        if self.day_only:
            return self.date.date().isoformat()
        date = self.date.astimezone(UTC) if utc and self.date.tzinfo else self.date
        return date.isoformat(" ").replace("+00:00", "Z")


@dataclass(slots=True)
class Entry:
    item: Media
    evidence: list[Evidence] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    conflict: bool = False
    choice: int | None = None
    destination: str = ""
    camera_zone: ZoneInfo | None = None
    confirmed_creation: bool = False

    def displayed(self, utc=False):
        """One presentation conversion, never applied to the source evidence."""
        selected = self.selected
        if not selected or selected.day_only or not selected.date.tzinfo:
            return selected
        zone = UTC if utc else self.camera_zone
        if zone is None:
            return selected
        return Evidence(selected.source, selected.date.astimezone(zone))

    @property
    def selected(self):
        if self.choice == -1 or not self.evidence:
            return None
        return self.evidence[self.choice or 0]

    @property
    def status(self):
        if self.choice is not None:
            return "Reviewed"
        if self.conflict:
            return "Conflict"
        if not self.selected:
            return "Undated"
        if self.confirmed_creation:
            return "Dated"
        if self.selected.source == "Filename" or self.selected.source.endswith((" digitized", " creation")):
            return "Estimated"
        return "Dated"


def parse_date(raw, offset=None):
    if not isinstance(raw, str):
        return None
    value = re.sub(r"^(\d{4}):(\d{2}):(\d{2})", r"\1-\2-\3", raw.strip())
    if not re.fullmatch(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:?\d\d)?", value):
        return None
    if offset and not re.search(r"(?:Z|[+-]\d\d:?\d\d)$", value):
        if not isinstance(offset, str) or not re.fullmatch(r"[+-]\d\d:?\d\d", offset):
            return None
        value += offset
    zone = re.search(r"[+-](\d\d):?(\d\d)$", value)
    if zone and (int(zone[2]) >= 60 or int(zone[1]) * 60 + int(zone[2]) > 14 * 60):
        return None
    try:
        date = datetime.fromisoformat(value)
        if date.year < 1800 or date.year > 9998:
            return None
        return date
    except ValueError:
        return None


def filename_date(name):
    match = DATE_NAME.search(Path(name).stem)
    if match:
        parts = [int(v or 0) for v in match.groups()]
        try:
            return Evidence("Filename", datetime(*parts), match[4] is None)
        except ValueError:
            pass
    return None


def localize(date, zone):
    """Return a fixed offset only if this wall time has exactly one UTC instant."""
    if date.tzinfo or zone is None:
        return date
    offsets = set()
    for fold in (0, 1):
        candidate = date.replace(tzinfo=zone, fold=fold)
        round_trip = candidate.astimezone(UTC).astimezone(zone)
        if round_trip.replace(tzinfo=None) == date:
            offsets.add(candidate.utcoffset())
    if len(offsets) != 1:
        return None
    from datetime import timezone
    return date.replace(tzinfo=timezone(offsets.pop()))


def reconcile(item, fields, tool, notes, camera_zone=None):
    entry = Entry(item, notes=notes, camera_zone=camera_zone)

    def add(source, raw, offset=None):
        if not raw:
            return
        date = parse_date(raw, offset)
        if date is None:
            notes.append(f"Invalid date ignored · {source}")
        elif not any(e.source == source and e.date == date for e in entry.evidence):
            entry.evidence.append(Evidence(source, date))

    photo = item.kind == "Photo"
    if photo:
        add(f"{tool} original", fields.get("SubSecDateTimeOriginal") or fields.get("DateTimeOriginal"),
            fields.get("OffsetTimeOriginal"))
    else:
        for tags in fields:
            add(f"{tool} capture", tags.get("com.apple.quicktime.creationdate"))
    meta = getattr(item, "metadata", None)
    if meta:
        if meta.taken:
            add("Takeout capture", meta.taken, "+00:00")
        if meta.created:
            notes.append(f"Takeout creation · {meta.created} UTC (context only)")
    elif getattr(item, "status", "") == "Ambiguous":
        notes.append("Ambiguous Takeout sidecars excluded.")
    if photo:
        add(f"{tool} digitized", fields.get("CreateDate"), fields.get("OffsetTimeDigitized"))
    else:
        for tags in fields:
            add(f"{tool} creation", tags.get("creation_time"))
    guess = filename_date(item.path)
    if guess:
        entry.evidence.append(guess)
    if not entry.evidence:
        notes.append("No usable capture date found.")
        return entry
    if camera_zone:
        for i, evidence in enumerate(entry.evidence):
            if evidence.date.tzinfo or evidence.day_only:
                continue
            local = localize(evidence.date, camera_zone)
            if local is None:
                entry.conflict = True
                notes.append(f"{evidence.source} · ambiguous or nonexistent time in {camera_zone.key}.")
            else:
                entry.evidence[i] = Evidence(evidence.source, local)
                notes.append(f"{evidence.source} · assumed {camera_zone.key}.")
    first = entry.evidence[0]
    for other in entry.evidence[1:]:
        if other.day_only:
            different = entry.displayed().date.date() != other.date.date()
        elif bool(first.date.tzinfo) != bool(other.date.tzinfo):
            different = first.date.replace(tzinfo=None) != other.date.replace(tzinfo=None)
            notes.append("Missing offset prevents an absolute time comparison.")
        else:
            delta = abs((first.date - other.date).total_seconds())
            # A phone may name a video at recording start and finalize it later.
            # Small filename drift is advisory only after both offsets are known.
            filename = other.source == "Filename" and bool(first.date.tzinfo)
            different = delta > (120 if filename else 2)
            if filename and not different:
                if delta > 2:
                    notes.append(f"Filename differs by {delta:.0f} seconds. Using metadata.")
                if first.source.endswith(" creation"):
                    entry.confirmed_creation = True
        entry.conflict |= different
    return entry


def recover(items, cancelled, progress, camera_zone=None):
    def check():
        if cancelled():
            raise Cancelled

    check()
    tools = {"Photo": locate("exiftool"), "Video": locate("ffprobe")}
    results = []
    with Reader() as reader:
        for i, item in enumerate(items, 1):
            check()
            progress(f"Reading dates · {i:,} of {len(items):,}")
            notes = []
            try:
                fields, tool = embedded(reader, item, tools, check, notes)
            except Cancelled:
                raise
            except Exception as exc:
                notes.append(f"Embedded metadata unavailable ({type(exc).__name__}).")
                fields, tool = ({} if item.kind == "Photo" else []), ""
            results.append(reconcile(item, fields, tool, notes, camera_zone))
    check()
    return results


def safe_name(path):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", Path(path).name).rstrip(" .")
    if re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", name.split(".")[0].strip(), re.I):
        name = "_" + name
    return name or "unnamed"


def plan(entries, layout=0, utc=False):
    """Resolve collisions over the entire preview before applying display filters."""
    def sort_key(row):
        choice = row.displayed(utc)
        date = choice.date if choice else datetime.max
        return not choice, date.replace(tzinfo=None), row.item.path, row.item.zip_offset or 0

    ordered = sorted(entries, key=sort_key)
    used = set()
    counters = {}
    for row in ordered:
        choice = row.displayed(utc)
        folder = "Undated"
        if choice:
            date = choice.date
            folder = date.strftime(LAYOUTS[layout])
        name = Path(safe_name(row.item.path))
        stem, ext = name.stem[:100], name.suffix
        base = unicodedata.normalize("NFC", f"{folder}/{stem}{ext}").casefold()
        number = counters.get(base, 1)
        while True:
            suffix = "" if number == 1 else f" ({number})"
            target = f"{folder}/{stem}{suffix}{ext}"
            key = unicodedata.normalize("NFC", target).casefold()
            number += 1
            if key not in used:
                break
        counters[base] = number
        used.add(key)
        row.destination = target
    return ordered
