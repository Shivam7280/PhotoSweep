"""Read capture metadata through bounded pipes or seekable read-only streams."""

import json
import os
import shutil
import sys
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from .scanner import Cancelled

HEADER_LIMIT = 8 * 1024 * 1024
FORMATS = "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpeg,mpegts,asf"
VIDEO_KEYS = "creation_time,com.apple.quicktime.creationdate"


def locate(name):
    if getattr(sys, "frozen", False):
        # Self-contained builds use the bundled Pillow and PyAV readers.
        return None
    programs = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "Programs"
    pattern = "ExifTool/exiftool.exe" if name == "exiftool" else "FFmpeg/*/bin/ffprobe.exe"
    for path in sorted(programs.glob(pattern), reverse=True):
        if path.is_file():
            return str(path)
    return shutil.which(name)


def run_json(args, data, check, timeout=15):
    """Keep cancellation responsive even during blocking Windows pipe writes."""
    check()
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"},
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as process:
        with ThreadPoolExecutor(max_workers=1) as executor:
            task = executor.submit(process.communicate, data)
            deadline = time.monotonic() + timeout
            try:
                while not task.done():
                    check()
                    if time.monotonic() > deadline:
                        raise TimeoutError
                    time.sleep(0.03)
                output, _ = task.result()
            finally:
                if process.poll() is None:
                    process.kill()
        if process.returncode:
            raise ValueError("Metadata reader failed")
    return json.loads(output)


def photo_fields(stream, binary, check):
    if binary:
        args = [binary, "-config", "", "-j", "-MIMEType", "-DateTimeOriginal", "-OffsetTimeOriginal",
                "-CreateDate", "-OffsetTimeDigitized", "-SubSecDateTimeOriginal", "-"]
        tags = run_json(args, stream.read(HEADER_LIMIT), check)[0]
        mime = tags.get("MIMEType", "")
        if "Error" in tags or not mime.startswith("image/"):
            raise ValueError("Unreadable photo")
        return tags
    with Image.open(stream) as image:
        exif = image.getexif()
        fields = {**exif, **exif.get_ifd(0x8769)}
        return {name: fields.get(tag) for name, tag in (
            ("DateTimeOriginal", 36867), ("OffsetTimeOriginal", 36881),
            ("CreateDate", 36868), ("OffsetTimeDigitized", 36882))}


def video_fields(stream, binary, check):
    if binary:
        args = [binary, "-v", "error", "-protocol_whitelist", "pipe",
                "-format_whitelist", FORMATS, "-select_streams", "v:0",
                "-show_entries", f"format_tags={VIDEO_KEYS}:stream_tags={VIDEO_KEYS}",
                "-of", "json", "pipe:0"]
        data = run_json(args, stream.read(HEADER_LIMIT), check)
        return [data.get("format", {}).get("tags", {}),
                *(track.get("tags", {}) for track in data.get("streams", []))]
    import av

    with av.open(stream, "r", options={"format_whitelist": FORMATS,
                                       "protocol_whitelist": "none"}) as container:
        return [dict(container.metadata), *(dict(s.metadata) for s in container.streams.video)]


def embedded(reader, item, tools, check, notes):
    photo = item.kind == "Photo"
    name = "ExifTool" if photo else "FFprobe"
    fallback = "Pillow" if photo else "PyAV"
    binary = tools.get(item.kind)
    method = photo_fields if photo else video_fields
    if not binary:
        notes.append(f"{name} unavailable. Using {fallback}.")
    with reader.open(item) as stream:
        # A video can have its movie header at the end. A short stdin pipe
        # cannot seek there and needlessly fails on many phone recordings.
        if not photo and item.size > HEADER_LIMIT:
            try:
                return method(stream, None, check), fallback
            except Cancelled:
                raise
            except Exception:
                if not binary:
                    raise
                stream.seek(0)
                notes.append("Seekable video reader failed. Checking the initial header.")
        if binary:
            try:
                fields = method(stream, binary, check)
                if item.size <= HEADER_LIMIT or (any(fields) if not photo else
                                                  fields.get("DateTimeOriginal")):
                    return fields, name
            except Cancelled:
                raise
            except (OSError, TimeoutError, ValueError, IndexError, KeyError, TypeError):
                notes.append(f"{name} could not read the header. Trying {fallback}.")
            stream.seek(0)
        check()
        return method(stream, None, check), fallback
