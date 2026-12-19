"""Session-only, read-only duplicate grouping and visual candidate search."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from io import BytesIO

from .content import Reader, digest, identical
from .scanner import Cancelled, Media

PAIR_LIMIT = 5000
PREVIEW_BUDGET = 64 * 1024 * 1024
MAX_PIXELS = 80_000_000


@dataclass(slots=True)
class Results:
    exact: list[tuple[Media, ...]] = field(default_factory=list)
    similar: list[tuple[Media, Media, int]] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    previews: dict[Media, bytes] = field(default_factory=dict)
    limited: bool = False
    preview_limit: bool = False

    @property
    def extra_bytes(self):
        return sum(group[0].size * (len(group) - 1) for group in self.exact)


def video_frames(stream, check):
    import av

    # Restrict demuxers to standalone containers and disable external protocols.
    options = {"format_whitelist": "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpeg,mpegts,asf",
               "protocol_whitelist": "none"}
    with av.open(stream, mode="r", options=options) as container:
        video = container.streams.video[0]
        if not video.duration and not container.duration:
            raise ValueError("Unknown video duration")
        duration = float(video.duration * video.time_base if video.duration
                         else container.duration / av.time_base)
        if duration <= 0 or video.cctx.width * video.cctx.height > MAX_PIXELS:
            raise ValueError("Unsupported video")
        start = video.start_time or 0
        frames = []
        for fraction in (0.2, 0.5, 0.8):
            check()
            target = start + int(duration * fraction / video.time_base)
            container.seek(target, stream=video, backward=True)
            chosen = None
            for frame in container.decode(video):
                check()
                chosen = frame
                if frame.pts is None or frame.pts >= target:
                    break
            if chosen is None:
                raise ValueError("Missing frame")
            image = chosen.to_image()
            image.thumbnail((320, 320))
            frames.append(image)
        return frames, duration


def fingerprint(reader, item, check):
    import imagehash
    from PIL import Image, ImageOps

    with reader.open(item) as stream:
        if item.kind == "Photo":
            with Image.open(stream) as source:
                if source.width * source.height > MAX_PIXELS:
                    raise ValueError("Image too large")
                source.thumbnail((384, 384))
                frames = [ImageOps.exif_transpose(source).convert("RGB")]
            duration = 0
        else:
            frames, duration = video_frames(stream, check)
    hashes = tuple(int(str(imagehash.phash(frame)), 16) for frame in frames)
    colors = b"".join(frame.resize((8, 8)).tobytes() for frame in frames)
    preview = BytesIO()
    middle = frames[len(frames) // 2]
    middle.thumbnail((175, 140))
    middle.save(preview, format="JPEG", quality=75)
    return hashes, colors, duration, preview.getvalue()


def bands(value, threshold):
    # At most k changed bits leave one of k+1 disjoint bands untouched.
    for index in range(threshold + 1):
        start = index * 64 // (threshold + 1)
        end = (index + 1) * 64 // (threshold + 1)
        yield index, (value >> start) & ((1 << (end - start)) - 1)


def compare_images(features, result, threshold, check):
    index = defaultdict(list)
    for item, (hashes, colors, duration, _) in features.items():
        check()
        keys = [(item.kind, band, value) for band, value in bands(hashes[0], threshold)]
        seen = set()
        for key in keys:
            for other in index[key]:
                check()
                if other in seen:
                    continue
                seen.add(other)
                previous, grid, length, _ = features[other]
                if abs(duration - length) > max(0.25, 0.05 * max(duration, length)):
                    continue
                distance = max((a ^ b).bit_count() for a, b in zip(hashes, previous))
                if distance > threshold:
                    continue
                if sum(abs(a - b) for a, b in zip(colors, grid)) > 24 * len(grid):
                    continue
                result.similar.append((other, item, distance))
                if len(result.similar) >= PAIR_LIMIT:
                    result.limited = True
                    return
            index[key].append(item)


def analyze(items, cancelled, progress, threshold=6, visual=True):
    if not 0 <= threshold <= 8:
        raise ValueError("Distance must be between 0 and 8")

    def check():
        if cancelled():
            raise Cancelled

    result = Results()
    sizes = Counter(item.size for item in items)
    buckets = defaultdict(list)
    representatives = []
    features = {}
    with Reader() as reader:
        for n, item in enumerate(items):
            check()
            if n % 20 == 0:
                progress(f"Checking exact copies · {n:,} of {len(items):,}")
            if sizes[item.size] == 1:
                representatives.append(item)
                continue
            try:
                groups = buckets[item.size, digest(reader, item, check)]
                for group in groups:
                    if identical(reader, group[0], item, check):
                        group.append(item)
                        break
                else:
                    groups.append([item])
                    representatives.append(item)
            except Cancelled:
                raise
            except Exception as exc:
                result.issues.append(f"Content read failed ({type(exc).__name__}) · {item.path}")
        result.exact = [tuple(group) for groups in buckets.values() for group in groups
                        if len(group) > 1]
        if visual:
            remaining = PREVIEW_BUDGET
            for n, item in enumerate(representatives):
                check()
                if n % 10 == 0:
                    progress(f"Reading visual features · {n:,} of {len(representatives):,}")
                try:
                    hashes, colors, duration, thumb = fingerprint(reader, item, check)
                    if len(thumb) > remaining:
                        result.preview_limit = True
                        thumb = b""
                    remaining -= len(thumb)
                    features[item] = hashes, colors, duration, thumb
                except Cancelled:
                    raise
                except Exception as exc:
                    result.issues.append(f"Visual read failed ({type(exc).__name__}) · {item.path}")
            progress("Comparing visual features…")
            compare_images(features, result, threshold, check)
            for group in result.exact:
                if group[0] in features:
                    result.previews[group[0]] = features[group[0]][3]
            for first, second, _ in result.similar:
                for item in (first, second):
                    result.previews[item] = features[item][3]
            result.similar.sort(key=lambda pair: pair[2])
    check()
    return result
