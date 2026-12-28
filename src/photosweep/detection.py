"""Local image review. Recognition output and predictions are never persisted."""

from collections import Counter
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

from .analysis import MAX_PIXELS, PREVIEW_BUDGET
from .content import Reader
from .features import TextStats, executable, measure, recognize
from .scanner import Cancelled, Media

CATEGORIES = ("Screenshot", "Document", "Quality")


@dataclass(slots=True)
class Finding:
    item: Media
    categories: tuple[str, ...]
    reasons: tuple[str, ...]
    preview: bytes = b""


@dataclass(slots=True)
class Detection:
    processed: int = 0
    findings: list[Finding] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def counts(self):
        return Counter(label for finding in self.findings for label in finding.categories)


def classifier():
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    return ort.InferenceSession(Path(__file__).with_name("layout.onnx").read_bytes(),
                                sess_options=options, providers=["CPUExecutionProvider"])


def predict(session, rgb, size, name, text):
    values, quality = measure(rgb, name, text or TextStats())
    categories, reasons = [], []
    if text is not None:
        scores = session.run(["classes"], {"features": values[None, :]})[0][0]
        label = int(scores.argmax())
        # Dense texture (crowds, confetti) produces plausible OCR noise.
        # Require a light, low-colour page or specific document evidence.
        _, page, _, _, _, light, dark, colour, flat = values[:9]
        paper = light >= 0.38 and dark <= 0.35 and colour <= 0.28
        document = (text.words >= 5 and paper and (text.document >= 1 or text.words >= 20)
                    or text.words >= 5 and text.document >= 3 and colour < 0.38
                    or page and text.words >= 3 and (paper or text.document >= 2))
        screen = text.ui >= 2 or bool(values[0]) or (text.ui and flat >= 0.68 and text.words >= 5)
        if label and scores[label] >= 0.70 and (screen if label == 1 else document):
            categories.append(CATEGORIES[label - 1])
            reasons.append(f"{categories[0]} · model score {scores[label]:.0%}")
        reasons.append(f"OCR · Words {text.words} · Interface terms {text.ui} · "
                       f"Document terms {text.document}")
    if values[0] and not categories:
        categories.append("Screenshot")
        reasons.append("Screenshot filename pattern")
    if min(size) < 180 or size[0] * size[1] < 90_000:
        quality.append("Low resolution")
    if quality:
        categories.append("Quality")
        reasons.extend(quality)
    reasons.append(f"{size[0]} × {size[1]} pixels")
    return tuple(categories), tuple(reasons)


def detect(items, cancelled, progress):
    def check():
        if cancelled():
            raise Cancelled

    check()
    report = Detection()
    binary = executable()
    session = classifier()
    if not binary:
        report.warnings.append("Tesseract missing. Only filename and quality checks ran.")
    photos = [item for item in items if item.kind == "Photo"]
    budget = PREVIEW_BUDGET
    with Reader() as reader:
        for number, item in enumerate(photos, 1):
            check()
            progress(f"Checking image {number:,} of {len(photos):,}")
            try:
                with reader.open(item) as stream, Image.open(stream) as source:
                    size = source.size
                    if size[0] * size[1] > MAX_PIXELS:
                        raise ValueError("Image too large")
                    source.thumbnail((1500, 1500))
                    image = ImageOps.exif_transpose(source).convert("RGB")
                check()
                rgb = np.asarray(image)
                text = None
                if binary:
                    try:
                        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
                        try:
                            text = recognize(binary, gray, check)
                        except TimeoutError:
                            # Dense textures can overwhelm sparse-text recognition.
                            # Retry once without changing the quality or preview image.
                            check()
                            height, width = gray.shape
                            if max(height, width) <= 750:
                                raise
                            scale = 750 / max(height, width)
                            small = cv2.resize(gray, (max(1, round(width * scale)),
                                                     max(1, round(height * scale))),
                                               interpolation=cv2.INTER_AREA)
                            text = recognize(binary, small, check)
                            note = "Some OCR checks used smaller previews after a timeout."
                            if note not in report.warnings:
                                report.warnings.append(note)
                    except (OSError, TimeoutError, ValueError) as exc:
                        report.issues.append(f"OCR failed ({type(exc).__name__}) · {item.path}")
                check()
                categories, reasons = predict(session, rgb, size, Path(item.path).name, text)
                if categories:
                    image.thumbnail((420, 320))
                    buffer = BytesIO()
                    image.save(buffer, format="JPEG", quality=80)
                    preview = buffer.getvalue()
                    if len(preview) > budget:
                        preview = b""
                        if "Preview limit reached." not in report.warnings:
                            report.warnings.append("Preview limit reached.")
                    budget -= len(preview)
                    report.findings.append(Finding(item, categories, reasons, preview))
                report.processed += 1
            except Cancelled:
                raise
            except Exception as exc:
                report.issues.append(f"Image check failed ({type(exc).__name__}) · {item.path}")
    check()
    return report
