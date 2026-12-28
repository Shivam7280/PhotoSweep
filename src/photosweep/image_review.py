"""Manual review of local OCR, image classification and quality suggestions."""

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QStringListModel
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QLabel, QListView, QPlainTextEdit,
    QPushButton, QVBoxLayout, QWidget,
)

from .detection import CATEGORIES, Detection, detect
from .review import caption, location
from .scanner import Cancelled


class DetectionWorker(QThread):
    progress = Signal(str)

    def __init__(self, items):
        super().__init__()
        self.items = items
        self.result = None
        self.error = ""
        self.cancelled = False

    def run(self):
        try:
            self.result = detect(self.items, self.isInterruptionRequested, self.progress.emit)
        except Cancelled:
            self.error = "Image review cancelled."
        except Exception as exc:
            self.error = f"Image review failed ({type(exc).__name__}). Check the model installation."


class ImageReview(QWidget):
    def __init__(self):
        super().__init__()
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(12)
        header = QHBoxLayout()
        self.scope = caption("")
        header.addWidget(self.scope, 1)
        self.run = QPushButton("Check images")
        header.addWidget(self.run)
        page.addLayout(header)
        self.summary = caption("")
        page.addWidget(self.summary)
        controls = QHBoxLayout()
        self.category = QComboBox()
        self.category.addItems(["All suggestions", *CATEGORIES, "Dismissed", "Read issues"])
        controls.addWidget(self.category, 1)
        self.dismiss = QPushButton("Dismiss suggestion")
        self.dismiss.setObjectName("secondary")
        self.dismiss.clicked.connect(self.toggle)
        controls.addWidget(self.dismiss)
        page.addLayout(controls)
        body = QHBoxLayout()
        self.rows = QStringListModel(self)
        self.listing = QListView()
        self.listing.setModel(self.rows)
        self.listing.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.listing.selectionModel().currentChanged.connect(self.select)
        body.addWidget(self.listing, 2)
        right = QVBoxLayout()
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignCenter)
        right.addWidget(self.preview)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        right.addWidget(self.detail, 1)
        body.addLayout(right, 3)
        page.addLayout(body, 1)
        page.addWidget(caption("Suggestions only. Dismissing an image hides it from this review. "
                               "Originals stay untouched."))
        self.category.currentTextChanged.connect(self.populate)
        self.reset(0)

    def reset(self, count):
        self.run.setEnabled(bool(count))
        noun = "photo" if count == 1 else "photos"
        self.scope.setText(f"{count:,} {noun} in the full library" if count else
                           "Scan a folder or import Takeout photos first.")
        self.display(Detection())
        self.summary.setText("Check for screenshots, documents and quality issues using local English OCR.")

    def display(self, report):
        self.report = report
        self.dismissed = set()
        counts = report.counts()
        totals = [f"{report.processed:,} checked"]
        for number, noun in ((counts["Screenshot"], "screenshot"), (counts["Document"], "document"),
                             (counts["Quality"], "quality flag"), (len(report.issues), "issue")):
            totals.append(f"{number:,} {noun}" + ("" if number == 1 else "s"))
        if report.issues:
            totals.append("Select Read issues below for details")
        self.summary.setText(" · ".join(totals + report.warnings))
        self.category.setCurrentText("Read issues" if report.issues and not report.findings
                                     else "All suggestions")
        self.populate()

    def populate(self):
        category = self.category.currentText()
        self.preview.hide()
        self.preview.clear()
        self.detail.clear()
        self.dismiss.setEnabled(False)
        self.dismiss.setText("Restore suggestion" if category == "Dismissed" else "Dismiss suggestion")
        self.visible = []
        if category == "Read issues":
            labels = self.report.issues
        else:
            self.visible = [f for f in self.report.findings
                            if (f.item in self.dismissed) == (category == "Dismissed")
                            and (category not in CATEGORIES or category in f.categories)]
            labels = [f"{' + '.join(f.categories)} · {Path(f.item.path).name}" for f in self.visible]
        self.rows.setStringList(labels)
        if labels:
            self.listing.setCurrentIndex(self.rows.index(0))
        else:
            self.detail.setPlaceholderText("Nothing to review in this category.")

    def select(self, current, previous):
        if not current.isValid():
            return
        if self.category.currentText() == "Read issues":
            self.detail.setPlainText(self.report.issues[current.row()])
            return
        finding = self.visible[current.row()]
        self.dismiss.setEnabled(True)
        self.detail.setPlainText("\n".join([*finding.reasons, "", location(finding.item)]))
        self.preview.setVisible(bool(finding.preview))
        if finding.preview:
            image = QPixmap()
            image.loadFromData(finding.preview)
            self.preview.setPixmap(image.scaled(300, 190, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def toggle(self):
        index = self.listing.currentIndex()
        if index.isValid() and self.visible:
            self.dismissed.symmetric_difference_update({self.visible[index.row()].item})
            self.populate()
