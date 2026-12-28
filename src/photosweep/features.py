"""Measure image layout and aggregate local OCR signals. Never retain recognized text."""

import os
import re
import shutil
import sys
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

UI_WORDS = set("settings search notifications battery account wifi bluetooth messages privacy "
               "display contacts network send inbox cancel download edit menu file view help".split())
PAGE_WORDS = set("invoice receipt subtotal total amount due tax payment date statement balance "
                 "bill order quantity price page address signature agreement account".split())


@dataclass(frozen=True)
class TextStats:
    words: int = 0
    ui: int = 0
    document: int = 0


def executable():
    if getattr(sys, "frozen", False):
        bundled = Path(sys.executable).parent / "ocr" / "tesseract.exe"
        return str(bundled) if bundled.is_file() else None
    standard = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Tesseract-OCR/tesseract.exe"
    return str(standard) if standard.is_file() else shutil.which("tesseract")


def recognize(binary, gray, check, timeout=15):
    check()
    payload = cv2.imencode(".png", gray)[1].tobytes()
    args = [binary, "stdin", "stdout", "-l", "eng", "--psm", "11", "tsv"]
    if getattr(sys, "frozen", False):
        args[-1:] = ["--tessdata-dir", str(Path(binary).parent / "tessdata"),
                     "-c", "tessedit_create_tsv=1"]
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env={**os.environ, "OMP_THREAD_LIMIT": "1"},
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as process:
        deadline = time.monotonic() + timeout
        try:
            while True:
                check()
                if time.monotonic() >= deadline:
                    raise TimeoutError("OCR timed out")
                try:
                    output, _ = process.communicate(payload, timeout=0.15)
                    break
                except subprocess.TimeoutExpired:
                    payload = None
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate()
        if process.returncode:
            raise OSError("OCR failed")
    words = ui = document = 0
    for line in output.decode("utf-8", "replace").splitlines():
        fields = line.split("\t", 11)
        if len(fields) == 12 and fields[0] == "5" and float(fields[10]) >= 50:
            token = fields[11].casefold().strip(".,:;!?()$#")
            if any(c.isalnum() for c in token):
                words += 1
                ui += token in UI_WORDS
                document += token in PAGE_WORDS
    return TextStats(words, ui, document)


def measure(rgb, name, text):
    height, width = rgb.shape[:2]
    ratio = max(height, width) / min(height, width)
    scale = 512 / max(height, width)
    small = cv2.resize(rgb, (max(1, round(width * scale)), max(1, round(height * scale))),
                       interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
    light = float(np.mean(gray >= 210))
    dark = float(np.mean(gray <= 48))
    contrast = float(gray.std())
    sharpness = float(cv2.Laplacian(gray, cv2.CV_32F).var())
    saturation = float(np.mean(cv2.cvtColor(small, cv2.COLOR_RGB2HSV)[:, :, 1] > 60))
    edge = float(np.mean(cv2.Canny(gray, 60, 140) > 0))
    flat = float(np.mean(np.abs(np.diff(gray.astype(np.int16), axis=1)) <= 2)) if gray.shape[1] > 1 else 1.
    screen = bool(re.search(r"screen[ _-]?(shot|capture)|snipping[ _-]?tool", name, re.I))
    page = bool(re.search(r"invoice|receipt|document|scan[_ -]?\d", name, re.I))
    values = [screen, page, min(text.words / 20, 1), min(text.ui / 2, 1),
              min(text.document / 2, 1), light, dark, saturation, flat, min(edge * 10, 1),
              ratio >= 1.72, height > width, min(sharpness / 1500, 1)]
    quality = []
    if gray.mean() < 12:
        quality.append("Very dark")
    elif gray.mean() > 246 and contrast < 15:
        quality.append("Nearly white")
    elif contrast < 5:
        quality.append("Almost uniform colour")
    elif sharpness < 12 and contrast > 18 and text.words < 3:
        quality.append("Possible blur · low edge detail")
    return np.array(values, dtype=np.float32), quality
