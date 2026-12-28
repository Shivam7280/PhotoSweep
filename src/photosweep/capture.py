"""Optional capture repair. Return patches for a new copy, never write to the source."""
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image

from .metadata import video_fields

JPEG = {".jpg", ".jpeg", ".jpe"}
MOVIE = {".mov", ".mp4", ".m4v"}
EPOCH = datetime(1904, 1, 1, tzinfo=UTC)
JPEG_ALLOWANCE = 512


def jpeg_fields(stream):
    with Image.open(stream) as image:
        if image.format != "JPEG":
            raise ValueError("Unexpected JPEG format")
        exif = image.getexif()
        return {**exif, **exif.get_ifd(0x8769)}, "exif" in image.info


def jpeg_patch(stream, instant):
    fields, has_exif = jpeg_fields(stream)
    # Inserting another EXIF segment could hide existing orientation and GPS.
    if has_exif or fields:
        return []
    stream.seek(0)
    if stream.read(2) != b"\xff\xd8":
        return []
    offset = 2
    if stream.read(2) == b"\xff\xe0":  # Keep JFIF first.
        size = int.from_bytes(stream.read(2), "big")
        if size < 2:
            return []
        offset += size + 2
    zone = instant.strftime("%z")
    values = {36867: instant.strftime("%Y:%m:%d %H:%M:%S"),
              36881: zone[:3] + ":" + zone[3:]}
    if instant.microsecond:
        values[37521] = f"{instant.microsecond:06d}"
    exif = Image.Exif()
    exif[0x8769] = values
    data = exif.tobytes()
    segment = b"\xff\xe1" + (2 + len(data)).to_bytes(2, "big") + data
    if len(segment) > JPEG_ALLOWANCE:
        raise ValueError("Unexpected EXIF size")
    return [(offset, 0, segment)]


def movie_patches(stream, size, instant, check):
    """Only fill zero QuickTime creation fields in a simple, unfragmented movie."""
    import av

    seconds = int((instant.astimezone(UTC) - EPOCH).total_seconds())
    if seconds <= 0:
        return []
    with av.open(stream, "r", options={"format_whitelist": "mov,mp4,m4a,3gp,3g2,mj2",
                                       "protocol_whitelist": "none"}) as container:
        if not container.streams.video or any(
                key in tags for tags in [container.metadata, *(s.metadata for s in container.streams)]
                for key in ("creation_time", "com.apple.quicktime.creationdate")):
            return []
    patches = []
    seen = []
    budget = 4096

    def boxes(start, end, parent):
        nonlocal budget
        while start < end:
            check()
            budget -= 1
            if budget < 0 or end - start < 8:
                raise ValueError("Unsupported movie layout")
            stream.seek(start)
            length = int.from_bytes(stream.read(4), "big")
            name = stream.read(4)
            header = 8
            if length == 1:
                length = int.from_bytes(stream.read(8), "big")
                header = 16
            elif length == 0:
                length = end - start
            if length < header or start + length > end or name in (b"moof", b"mvex", b"cmov"):
                raise ValueError("Unsupported movie box")
            if not parent:
                seen.append(name)
            if (parent, name) in ((b"", b"moov"), (b"moov", b"trak"), (b"trak", b"mdia")):
                boxes(start + header, start + length, name)
            if (parent, name) in ((b"moov", b"mvhd"), (b"trak", b"tkhd"), (b"mdia", b"mdhd")):
                version = stream.read(4)
                if len(version) != 4 or version[0] not in (0, 1) or length < header + 24:
                    raise ValueError("Unsupported creation field")
                width = 8 if version[0] else 4
                if stream.read(width) != bytes(width):
                    raise ValueError("Keep existing timestamps")
                patches.append((start + header + 4, width, seconds.to_bytes(width, "big")))
                seen.append(name)
            start += length

    boxes(0, size, b"")
    if seen.count(b"moov") != 1 or seen.count(b"mvhd") != 1 or b"mdat" not in seen:
        return []
    return patches


def patches(stream, item, instant, check):
    ext = Path(item.path).suffix.lower()
    if not instant or not instant.tzinfo:
        return []
    try:
        if ext in JPEG:
            return jpeg_patch(stream, instant)
        if ext in MOVIE:
            return movie_patches(stream, item.size, instant, check)
    except (ValueError, OverflowError, OSError, Image.DecompressionBombError):
        # An unsupported structure never justifies rewriting metadata.
        return []
    finally:
        stream.seek(0)
    return []


def embedded_matches(path, instant, check):
    """Independent decoder check on the completed copy."""
    from .timeline import parse_date

    with path.open("rb") as stream:
        if path.suffix.lower() in JPEG:
            fields, _ = jpeg_fields(stream)
            date = parse_date(fields.get(36867), fields.get(36881))
            return bool(date and date.tzinfo and date == instant.replace(microsecond=0))
        if path.suffix.lower() in MOVIE:
            tags = video_fields(stream, None, check)
            date = parse_date(tags[0].get("creation_time"))
            return bool(date and date.tzinfo and date == instant.replace(microsecond=0))
    return False
