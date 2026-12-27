"""Duplicate review widgets. All file access happens on the analysis worker."""

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QStringListModel
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QLabel, QListView, QPlainTextEdit,
    QPushButton, QVBoxLayout, QWidget,
)

from .analysis import Results, analyze
from .library import size_text
from .scanner import Cancelled


class AnalysisWorker(QThread):
    progress = Signal(str)

    def __init__(self, items, threshold):
        super().__init__()
        self.items = items
        self.threshold = threshold
        self.result = None
        self.error = ""
        self.cancelled = False

    def run(self):
        try:
            self.result = analyze(self.items, self.isInterruptionRequested, self.progress.emit,
                                  threshold=self.threshold or 0, visual=self.threshold is not None)
        except Cancelled:
            self.error = "Analysis cancelled."
        except Exception as exc:
            self.error = f"Analysis failed ({type(exc).__name__})."


def caption(text):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextFormat(Qt.PlainText)
    label.setObjectName("muted")
    return label


def location(item):
    offset = f" · ZIP offset {item.zip_offset}" if item.zip_offset is not None else ""
    meta = getattr(item, "metadata", None)
    taken = f"\nTakeout capture · {meta.taken} UTC" if meta and meta.taken else ""
    return f"{size_text(item.size)}  ·  {item.path}{offset}{taken}"


class Review(QWidget):
    def __init__(self):
        super().__init__()
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(12)
        row = QHBoxLayout()
        self.scope = caption("")
        row.addWidget(self.scope, 1)
        self.mode = QComboBox()
        for title, value in (("Exact + similar", 6), ("Exact + strict", 3),
                             ("Exact + broader", 8), ("Exact only", None)):
            self.mode.addItem(title, value)
        row.addWidget(self.mode)
        self.run = QPushButton("Analyze library")
        row.addWidget(self.run)
        page.addLayout(row)
        self.summary = caption("")
        page.addWidget(self.summary)
        self.tabs = QComboBox()
        self.tabs.addItems(["Exact groups", "Similar pairs", "Read issues"])
        self.tabs.currentIndexChanged.connect(self.populate)
        page.addWidget(self.tabs)
        body = QHBoxLayout()
        self.rows = QStringListModel(self)
        self.listing = QListView()
        self.listing.setModel(self.rows)
        self.listing.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.listing.selectionModel().currentChanged.connect(self.select)
        body.addWidget(self.listing, 2)
        right = QVBoxLayout()
        images = QHBoxLayout()
        self.images = [QLabel(), QLabel()]
        for image in self.images:
            image.setAlignment(Qt.AlignCenter)
            image.setMinimumHeight(125)
            images.addWidget(image, 1)
        right.addLayout(images)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        right.addWidget(self.detail)
        body.addLayout(right, 3)
        page.addLayout(body, 1)
        page.addWidget(caption("Visual matches are suggestions. A smaller hash distance means "
                               "closer visual features. No files are changed."))
        self.reset(0)

    def reset(self, count):
        self.result = Results()
        self.run.setEnabled(count > 0)
        noun = "file" if count == 1 else "files"
        self.scope.setText(f"{count:,} {noun} in the full library" if count else
                           "Scan a folder or import Takeout first.")
        self.summary.setText("Compare file contents and look for similar photos and videos.")
        self.tabs.setCurrentIndex(0)
        self.populate()

    def display(self, result):
        self.result = result
        def count(rows, noun):
            return f"{len(rows):,} {noun}" + ("" if len(rows) == 1 else "s")

        text = (f"{count(result.exact, 'exact group')} · {size_text(result.extra_bytes)} in extra copies"
                f" · {count(result.similar, 'similar pair')} · {count(result.issues, 'read issue')}")
        if result.preview_limit:
            text += " · Preview memory limit reached"
        if result.limited:
            text += " · Pair limit reached"
        self.summary.setText(text)
        self.tabs.setCurrentIndex(0 if result.exact else 1 if result.similar else 2 if result.issues else 0)
        self.populate()

    def populate(self):
        page = self.tabs.currentIndex()
        if page == 0:
            labels = [f"{len(group)} copies  ·  {Path(group[0].path).name}"
                      for group in self.result.exact]
        elif page == 1:
            labels = [f"{distance}/64  ·  {Path(a.path).name}  /  {Path(b.path).name}"
                      for a, b, distance in self.result.similar]
        else:
            labels = self.result.issues
        self.clear_selection()
        self.rows.setStringList(labels)
        if labels:
            self.listing.setCurrentIndex(self.rows.index(0))
        else:
            self.detail.setPlaceholderText("No results in this category.")

    def clear_selection(self):
        for image in self.images:
            image.clear()
            image.hide()
        self.detail.clear()

    def select(self, current, previous):
        self.clear_selection()
        if not current.isValid():
            return
        index = current.row()
        page = self.tabs.currentIndex()
        if page == 2:
            self.detail.setPlainText(self.result.issues[index])
            return
        if page == 0:
            items = self.result.exact[index]
            heading = f"{len(items)} byte-identical files"
            previews = items[:1]
        else:
            a, b, distance = self.result.similar[index]
            items = previews = (a, b)
            heading = f"{a.kind} pair · perceptual hash distance {distance}/64"
        for image, item in zip(self.images, previews):
            data = self.result.previews.get(item)
            if data:
                pixmap = QPixmap()
                pixmap.loadFromData(data)
                image.setPixmap(pixmap.scaled(155, 125, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                image.show()
        self.detail.setPlainText("\n\n".join([heading, *(location(item) for item in items)]))
