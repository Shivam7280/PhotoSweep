"""Open inventory entries without extracting media or following links."""

import hashlib
import os
import stat
import zipfile
from contextlib import ExitStack, contextmanager
from pathlib import Path

from .scanner import linked

BLOCK = 1024 * 1024


def regular(path):
    if any(linked(p.lstat()) for p in reversed(path.parents)):
        raise ValueError("Linked parent")
    info = path.lstat()
    if linked(info) or not stat.S_ISREG(info.st_mode):
        raise ValueError("Not a regular file")
    return info


def signature(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


class Reader(ExitStack):
    """Keep one central directory per archive for the lifetime of a single job."""

    def __init__(self):
        super().__init__()
        self.archives = {}

    @contextmanager
    def open(self, item):
        if item.zip_offset is None:
            path = Path(item.path)
            before = regular(path)
            if item.modified_ns is not None and before.st_mtime_ns != item.modified_ns:
                raise ValueError("Source changed since inventory. Scan or import again.")
            if before.st_size != item.size:
                raise ValueError("Size changed")
            with path.open("rb") as stream:
                if signature(os.fstat(stream.fileno())) != signature(before):
                    raise ValueError("File changed")
                yield stream
                if signature(os.fstat(stream.fileno())) != signature(before):
                    raise ValueError("File changed")
        else:
            path = item.source
            before = regular(path)
            if item.modified_ns is not None and before.st_mtime_ns != item.modified_ns:
                raise ValueError("Source changed since inventory. Scan or import again.")
            if path not in self.archives:
                archive = self.enter_context(zipfile.ZipFile(path))
                entries = {e.header_offset: e for e in archive.infolist()}
                self.archives[path] = archive, entries, signature(before)
            archive, entries, stamp = self.archives[path]
            entry = entries.get(item.zip_offset)
            if (stamp != signature(before) or entry is None or entry.file_size != item.size
                    or f"{path}!/{entry.filename}" != item.path):
                raise ValueError("Archive changed")
            with archive.open(entry) as stream:
                yield stream
        if signature(regular(path)) != signature(before):
            raise ValueError("Source changed")


def digest(reader, item, check):
    result = hashlib.sha256()
    count = 0
    with reader.open(item) as stream:
        while True:
            check()
            block = stream.read(BLOCK)
            if not block:
                break
            result.update(block)
            count += len(block)
    if count != item.size:
        raise ValueError("Incomplete read")
    return result.digest()


def identical(reader, first, second, check):
    with reader.open(first) as left, reader.open(second) as right:
        remaining = first.size
        while remaining:
            check()
            size = min(remaining, BLOCK)
            a, b = left.read(size), right.read(size)
            if len(a) != size or a != b:
                return False
            remaining -= size
        return not left.read(1) and not right.read(1)
