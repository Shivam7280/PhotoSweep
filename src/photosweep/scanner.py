"""Inventory by extension without opening or modifying file contents."""

import os
import stat
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from collections.abc import Callable

PHOTOS = "jpg jpeg jpe png heic heif webp gif bmp tif tiff avif dng cr2 cr3 nef arw raf orf rw2"
VIDEOS = "mp4 mov m4v mkv avi webm mpg mpeg 3gp mts m2ts wmv"
KINDS = {f".{ext}": kind for kind, group in (("Photo", PHOTOS), ("Video", VIDEOS))
         for ext in group.split()}


@dataclass(frozen=True, slots=True)
class Media:
    path: str
    kind: str
    size: int
    modified_ns: int | None = field(default=None, kw_only=True, compare=False)
    zip_offset: int | None = field(default=None, kw_only=True)


class Cancelled(Exception):
    """The user stopped a scan before completion."""


def linked(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def scan(root: Path, cancelled: Callable[[], bool], progress: Callable[[int], None],
         *, on_json: Callable[[Path], None] | None = None) -> "Inventory":
    if any(linked(p.lstat()) for p in reversed(root.parents)):
        raise ValueError("Choose a folder outside links and junctions.")
    info = root.lstat()
    if linked(info) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("Select a regular folder, not a link or junction.")
    pending = [root]
    items: list[Media] = []
    skipped = 0
    while pending:
        folder = pending.pop()
        if cancelled():
            raise Cancelled
        try:
            if linked(folder.lstat()):
                skipped += 1
                continue
            with os.scandir(folder) as entries:
                for entry in entries:
                    if cancelled():
                        raise Cancelled
                    try:
                        info = entry.stat(follow_symlinks=False)
                        if linked(info):
                            skipped += 1
                        elif stat.S_ISDIR(info.st_mode):
                            pending.append(Path(entry.path))
                        elif stat.S_ISREG(info.st_mode):
                            kind = KINDS.get(Path(entry.name).suffix.lower())
                            if on_json and entry.name.lower().endswith(".json"):
                                on_json(Path(entry.path))
                            if kind:
                                items.append(Media(entry.path, kind, info.st_size, modified_ns=info.st_mtime_ns))
                                if len(items) % 250 == 0:
                                    progress(len(items))
                    except OSError:
                        skipped += 1
        except OSError:
            if folder == root:
                raise
            skipped += 1
    if cancelled():
        raise Cancelled
    return Inventory(root, items, skipped)


@dataclass(slots=True)
class Inventory:
    root: Path
    items: list[Media]
    skipped: int

    def summary(self):
        counts = Counter(item.kind for item in self.items)
        return counts["Photo"], counts["Video"], sum(item.size for item in self.items)
