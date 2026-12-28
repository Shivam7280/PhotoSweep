import sqlite3
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QStringListModel
from PySide6.QtWidgets import (
    QCheckBox, QListWidget, QListView, QPlainTextEdit,
    QAbstractItemView, QButtonGroup, QComboBox, QFileDialog, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QStackedWidget, QTableView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .history import History
from .export_view import ExportView, ExportWorker
from .image_review import DetectionWorker, ImageReview
from .library import Library, size_text
from .review import AnalysisWorker, Review
from .scanner import Cancelled, scan
from .takeout import Report, Imported, import_takeouts
from .timeline_view import TimelineView, TimelineWorker
from .theme import STYLE, landscape


class Worker(QThread):
    progress = Signal(int)

    def __init__(self, root, split=False):
        super().__init__()
        self.root = root
        self.split = split
        self.result = None
        self.error = ""

    def run(self):
        try:
            if isinstance(self.root, tuple):
                self.result = import_takeouts(self.root, self.isInterruptionRequested,
                                              self.progress.emit, split=self.split)
            else:
                self.result = scan(self.root, self.isInterruptionRequested, self.progress.emit)
            if self.isInterruptionRequested():
                self.result = None
                raise Cancelled
        except Cancelled:
            self.error = "Scan cancelled."
        except (ValueError, OSError) as exc:
            action = "import Takeout" if isinstance(self.root, tuple) else "scan folder"
            self.error = f"Could not {action}. {exc}"
        except Exception as exc:
            self.error = f"Scan failed ({type(exc).__name__})."


def label(text, style="muted"):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(style)
    return widget


def button(text, action, style="primary"):
    widget = QPushButton(text)
    widget.setObjectName(style)
    widget.setCursor(Qt.PointingHandCursor)
    widget.clicked.connect(action)
    return widget


def panel(parent, style="card", horizontal=False, padding=18):
    frame = QFrame()
    frame.setObjectName(style)
    parent.addWidget(frame)
    layout = QHBoxLayout(frame) if horizontal else QVBoxLayout(frame)
    layout.setContentsMargins(padding, padding, padding, padding)
    layout.setSpacing(10)
    return layout


def configure(table):
    table.verticalHeader().hide()
    table.verticalHeader().setDefaultSectionSize(36)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setShowGrid(False)
    table.setAlternatingRowColors(True)


class Window(QMainWindow):
    def __init__(self, database: Path):
        super().__init__()
        self.worker = None
        self.history = None
        self.has_scan = False
        self.setWindowTitle("PhotoSweep 1.0.0")
        self.resize(1080, 720)
        self.setMinimumSize(900, 625)
        self.setStyleSheet(STYLE)
        canvas = QWidget()
        canvas.setObjectName("canvas")
        self.setCentralWidget(canvas)
        layout = QHBoxLayout(canvas)
        layout.setContentsMargins(0, 0, 0, 0)
        rail = panel(layout, "rail", padding=16)
        rail.parentWidget().setFixedWidth(192)
        rail.addSpacing(12)
        rail.addWidget(label("  PhotoSweep", "brand"))
        rail.addSpacing(35)
        self.pages = QStackedWidget()
        self.nav = QButtonGroup(self)
        for index, name in enumerate(("Dashboard", "Media library", "Scan history", "Import Takeout", "Duplicates", "Image review", "Timeline", "Export")):
            nav = button(name, lambda checked, i=index: self.pages.setCurrentIndex(i), "nav")
            nav.setCheckable(True)
            self.nav.addButton(nav, index)
            rail.addWidget(nav)
            self.pages.addWidget(QWidget())
        self.nav.button(0).setChecked(True)
        rail.addStretch()
        rail.addWidget(label("   ●   Local only", "railNote"))
        rail.addWidget(label("   Read-only scanning", "railNote"))

        body = QVBoxLayout()
        layout.addLayout(body, 1)
        body.setContentsMargins(22, 24, 28, 18)
        body.setSpacing(16)
        header = QHBoxLayout()
        self.title = label("Dashboard", "title")
        self.pages.currentChanged.connect(
            lambda i: self.title.setText(self.nav.button(i).text()))
        header.addWidget(self.title)
        header.addStretch()
        self.next_step = button("", self.advance, "secondary")
        self.next_step.hide()
        header.addWidget(self.next_step)
        self.pages.currentChanged.connect(self.update_step)
        self.choose = button("＋  Scan folder", self.select_folder)
        header.addWidget(self.choose)
        body.addLayout(header)
        body.addWidget(self.pages)
        self.status = label("Ready to scan")
        self.status.setWordWrap(True)
        body.addWidget(self.status)

        self.dashboard()
        self.library()
        self.history_page()
        self.takeout_page()
        self.review = Review()
        self.page(4).addWidget(self.review)
        self.review.run.clicked.connect(self.start_analysis)
        self.images = ImageReview()
        self.page(5).addWidget(self.images)
        self.images.run.clicked.connect(lambda: self.start_analysis(images=True))
        self.timeline = TimelineView()
        self.page(6).addWidget(self.timeline)
        self.timeline.run.clicked.connect(lambda: self.start_analysis(timeline=True))
        self.exports = ExportView(self.timeline, self.review)
        self.page(7).addWidget(self.exports)
        self.exports.requested.connect(self.start_export)
        self.pages.currentChanged.connect(lambda i: self.exports.sync() if i == 7 else None)
        try:
            self.history = History(database)
            self.refresh()
        except (OSError, sqlite3.Error):
            self.status.setText("History unavailable. You can still scan folders.")
            self.clear.setEnabled(False)

    def update_step(self):
        index = self.pages.currentIndex()
        target = {1: 4, 4: 5, 5: 6, 6: 7}.get(index)
        if target == 5 and not self.images.run.isEnabled():
            target = 6
        available = target is not None and self.has_scan and bool(self.model.items)
        self.next_step.setVisible(available)
        self.next_step.setEnabled(not self.worker)
        if available:
            self.next_step.setText(f"Next · {self.nav.button(target).text()}  →")
            self.next_step.setProperty("page", target)

    def advance(self):
        if not self.worker and self.next_step.isVisible():
            self.nav.button(self.next_step.property("page")).click()

    def page(self, index):
        layout = QVBoxLayout(self.pages.widget(index))
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        return layout

    def dashboard(self):
        page = self.page(0)
        hero = panel(page, "hero", True, 20)
        details = QVBoxLayout()
        hero.addLayout(details, 1)
        self.headline = label("Start a Takeout migration", "heading")
        details.addWidget(self.headline)
        self.summary = label("Import ZIPs from multiple accounts, review duplicates and dates, then export verified copies.")
        self.summary.setWordWrap(True)
        details.addWidget(self.summary)
        self.browse = button("Choose folder", self.hero_action)
        actions = QHBoxLayout()
        self.takeout_action = button("Import Takeout", self.nav.button(3).click)
        actions.addWidget(self.takeout_action)
        self.browse.setObjectName("secondary")
        actions.addWidget(self.browse)
        actions.addStretch()
        details.addLayout(actions)
        hero.addWidget(landscape())
        cards = QHBoxLayout()
        cards.setSpacing(12)
        page.addLayout(cards)
        self.values = []
        for name in ("Media files", "Photos", "Videos", "Total size"):
            card = panel(cards, padding=14)
            card.addWidget(label(name))
            value = label("—", "number")
            card.addWidget(value)
            self.values.append(value)
        recent = panel(page)
        row = QHBoxLayout()
        row.addWidget(label("Recent scans", "heading"))
        row.addStretch()
        row.addWidget(button("View history", self.nav.button(2).click, "secondary"))
        recent.addLayout(row)
        self.empty = label("Your last three completed scans will appear here.")
        self.empty.setAlignment(Qt.AlignCenter)
        recent.addWidget(self.empty, 1)
        self.recent = self.history_table(recent)
        page.setStretch(page.count() - 1, 1)

    def library(self):
        page = self.page(1)
        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by file name or folder")
        self.search.setClearButtonEnabled(True)
        self.kind = QComboBox()
        self.kind.addItems(["All media", "Photo", "Video"])
        bar.addWidget(self.search)
        bar.addWidget(self.kind)
        self.metadata_filter = QComboBox()
        self.metadata_filter.addItems(["All statuses", "Matched", "Missing", "Ambiguous"])
        self.metadata_filter.hide()
        bar.addWidget(self.metadata_filter)
        page.addLayout(bar)
        self.match = label("Scan a folder to see its files here.")
        page.addWidget(self.match)
        self.model = Library()
        self.table = table = QTableView()
        table.setModel(self.model)
        table.setTextElideMode(Qt.ElideMiddle)
        configure(table)
        for index in (1, 2):
            table.horizontalHeader().setSectionResizeMode(index, QHeaderView.Fixed)
            table.setColumnWidth(index, 100)
        for index, width in ((3, 105), (4, 167)):
            table.horizontalHeader().setSectionResizeMode(index, QHeaderView.Fixed)
            table.setColumnWidth(index, width)
            table.hideColumn(index)
        table.horizontalHeader().setMinimumSectionSize(80)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        page.addWidget(table)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setMaximumHeight(140)
        self.details.setPlaceholderText("Select a file to inspect its source and metadata.")
        self.details.hide()
        page.addWidget(self.details)
        table.selectionModel().currentRowChanged.connect(self.show_details)
        self.metadata_filter.currentTextChanged.connect(self.apply_filter)
        self.search.textChanged.connect(self.apply_filter)
        self.kind.currentTextChanged.connect(self.apply_filter)

    def apply_filter(self):
        self.details.clear()
        self.model.filter(self.search.text(), self.kind.currentText(), self.metadata_filter.currentText())
        self.match.setText(f"{len(self.model.rows):,} of {len(self.model.items):,} files")

    def show_details(self, current, previous):
        if not current.isValid():
            return
        item = self.model.rows[current.row()]
        if not isinstance(item, Imported):
            return
        lines = [f"Source · {item.source}", f"Media · {item.path}", f"JSON · {item.status}"]
        meta = item.metadata
        if meta:
            lines += [f"Sidecar · {meta.path}", f"Title · {meta.title}",
                      f"Taken (UTC) · {meta.taken or 'Unknown'}",
                      f"Created (UTC) · {meta.created or 'Unknown'}",
                      f"Description · {meta.description}"]
        self.details.setPlainText("\n".join(lines))

    def takeout_page(self):
        page = self.page(3)
        page.addWidget(label("Add Google Photos ZIPs or extracted folders. Sources stay read-only.", "heading"))
        row = QHBoxLayout()
        self.add_folder = button("Add folder", self.pick_export, "secondary")
        self.add_zips = button("Add ZIP files", self.pick_zips)
        self.remove = button("Remove selected", self.remove_sources, "secondary")
        for control in (self.add_zips, self.add_folder, self.remove):
            row.addWidget(control)
        row.addStretch()
        page.addLayout(row)
        self.sources = QListWidget()
        self.sources.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.sources.setTextElideMode(Qt.ElideNone)
        self.sources.setSelectionMode(QAbstractItemView.ExtendedSelection)
        page.addWidget(self.sources)
        self.split = QCheckBox("Parts of one export · Match sidecars across sources")
        self.split.setEnabled(False)
        page.addWidget(self.split)
        tip = label("Separate accounts? Leave this off. Use it only for parts of a single Takeout export.")
        tip.setWordWrap(True)
        page.addWidget(tip)
        self.run_import = button("Import sources", self.start_import)
        self.run_import.setEnabled(False)
        page.addWidget(self.run_import, 0, Qt.AlignLeft)
        self.report = label("Import replaces the current library after it completes.")
        self.report.setWordWrap(True)
        page.addWidget(self.report)
        self.issues = QStringListModel(self)
        view = QListView()
        view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        view.setTextElideMode(Qt.ElideNone)
        view.setModel(self.issues)
        page.addWidget(view)

    def pick_export(self):
        path = QFileDialog.getExistingDirectory(
            self, "Add extracted export", "", QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
        if path:
            self.add_sources([path])

    def pick_zips(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Add Takeout archives", "", "ZIP archives (*.zip)", options=QFileDialog.DontResolveSymlinks)
        self.add_sources(paths)

    def add_sources(self, paths):
        existing = set(self.source_paths())
        for path in map(Path, paths):
            if path not in existing:
                self.sources.addItem(str(path))
                existing.add(path)
                self.split.setChecked(False)
        self.split.setEnabled(len(existing) > 1)
        self.run_import.setEnabled(bool(existing))

    def source_paths(self):
        return tuple(Path(self.sources.item(i).text()) for i in range(self.sources.count()))

    def remove_sources(self):
        for item in self.sources.selectedItems():
            self.sources.takeItem(self.sources.row(item))
            self.split.setChecked(False)
        self.split.setEnabled(self.sources.count() > 1)
        self.run_import.setEnabled(bool(self.sources.count()))

    def start_import(self):
        if self.worker:
            self.cancel()
        elif self.sources.count():
            self.start_scan(self.source_paths(), self.split.isChecked())

    def history_page(self):
        page = self.page(2)
        page.addWidget(label("Latest 100 scans · Only dates and totals are saved on this device."))
        self.records = self.history_table(page)
        self.clear = button("Clear history", self.clear_history, "secondary")
        page.addWidget(self.clear, 0, Qt.AlignRight)

    def history_table(self, layout):
        table = QTableWidget(0, 5)
        table.setHorizontalHeaderLabels(["Scanned", "Photos", "Videos", "Size", "Skipped"])
        configure(table)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Fixed)
        table.setColumnWidth(0, 185)
        layout.addWidget(table)
        return table

    def refresh(self):
        rows = self.history.recent()
        self.empty.setVisible(not rows)
        self.recent.setVisible(bool(rows))
        self.clear.setEnabled(bool(rows))
        for table, entries in ((self.recent, rows[:3]), (self.records, rows)):
            table.setRowCount(len(entries))
            for i, (date, photos, videos, size, skipped) in enumerate(entries):
                for j, value in enumerate((date, photos, videos, size_text(size), skipped)):
                    table.setItem(i, j, QTableWidgetItem(str(value)))

    def clear_history(self):
        if QMessageBox.question(self, "Clear history", "Remove all saved scan totals?") == QMessageBox.Yes:
            try:
                self.history.clear()
                self.refresh()
            except sqlite3.Error:
                self.status.setText("Could not clear history.")

    def hero_action(self):
        if self.worker:
            self.cancel()
        elif self.has_scan:
            self.nav.button(1).click()
        else:
            self.select_folder()

    def select_folder(self):
        if self.worker:
            self.cancel()
            return
        path = QFileDialog.getExistingDirectory(
            self, "Choose a media folder", "", QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
        if path:
            self.start_scan(Path(path))

    def start_export(self, worker):
        if self.worker:
            return
        self.worker = worker
        self.exports.setEnabled(False)
        for nav in self.nav.buttons():
            nav.setEnabled(False)
        self.choose.setText("Cancel verification" if worker.verify_roots else "Cancel export")
        self.status.setText("Checking files and destinations…")
        worker.progress.connect(self.status.setText)
        worker.finished.connect(self.export_finished)
        worker.start()

    def export_finished(self):
        worker, self.worker = self.worker, None
        worker.deleteLater()
        self.choose.setText("＋  Scan folder")
        for nav in self.nav.buttons():
            nav.setEnabled(True)
        self.exports.setEnabled(True)
        if not worker.verify_roots:
            self.exports.invalidate()
            if worker.result:
                self.exports.remember_export(worker.batches)
                self.exports.model.update_rows()
                for index, batch in enumerate(worker.batches):
                    if batch.files:
                        cell = self.exports.accounts.item(index, 2)
                        self.exports.accounts.blockSignals(True)
                        cell.setText(f"Verified · {len(batch.files):,} · {size_text(batch.size)}")
                        cell.setToolTip(str(batch.root))
                        self.exports.accounts.blockSignals(False)
        self.exports.message.setText(worker.error or worker.result)
        if worker.error:
            self.status.setText("Stopped · See Export for details.")
        elif worker.verify_roots:
            self.status.setText("Verification complete.")
        else:
            self.status.setText("Hover over Verified for output paths. Upload only the Media folders.")

    def start_analysis(self, *, images=False, timeline=False):
        if self.worker:
            self.cancel()
            return
        self.exports.setEnabled(False)
        self.timeline.run.setEnabled(timeline)
        if timeline:
            self.worker = TimelineWorker(self.model.items, self.timeline.camera_zone())
            self.timeline.camera.setEnabled(False)
            self.timeline.run.setText("Cancel recovery")
            self.review.run.setEnabled(False)
            self.images.run.setEnabled(False)
        elif images:
            self.worker = DetectionWorker(self.model.items)
            self.images.run.setText("Cancel analysis")
            self.review.run.setEnabled(False)
        else:
            self.worker = AnalysisWorker(self.model.items, self.review.mode.currentData())
            self.review.run.setText("Cancel analysis")
            self.images.run.setEnabled(False)
        self.next_step.setEnabled(False)
        self.review.mode.setEnabled(False)
        job = "Recovering dates" if timeline else "Checking images" if images else "Finding duplicates"
        self.headline.setText(job)
        self.choose.setText("Cancel analysis")
        self.browse.setText("Cancel analysis")
        self.run_import.setText("Cancel analysis")
        self.worker.progress.connect(self.status.setText)
        self.worker.finished.connect(self.analysis_finished)
        self.worker.start()

    def analysis_finished(self):
        worker, self.worker = self.worker, None
        worker.deleteLater()
        self.exports.setEnabled(True)
        self.headline.setText("Library ready")
        self.timeline.camera.setEnabled(True)
        self.timeline.run.setText("Recover dates")
        self.review.run.setText("Analyze library")
        self.images.run.setText("Check images")
        self.images.run.setEnabled(any(item.kind == "Photo" for item in self.model.items))
        self.timeline.run.setEnabled(bool(self.model.items))
        self.review.run.setEnabled(bool(self.model.items))
        self.review.mode.setEnabled(True)
        self.update_step()
        self.choose.setText("＋  Scan folder")
        self.browse.setText("Browse files")
        self.run_import.setText("Import sources")
        if worker.result is None or worker.cancelled:
            self.status.setText(worker.error or "Analysis cancelled.")
            return
        if isinstance(worker, TimelineWorker):
            self.timeline.display(worker.result)
            if self.pages.currentIndex() == 7:
                self.exports.sync()
            self.status.setText("Timeline ready · Review proposed dates and folders.")
            return
        if isinstance(worker, DetectionWorker):
            self.images.display(worker.result)
            self.status.setText("Image review complete · Suggestions stay on this device.")
            return
        self.review.display(worker.result)
        if self.pages.currentIndex() == 7:
            self.exports.sync()
        self.status.setText("Analysis complete · Review matches under Duplicates.")

    def start_scan(self, root, split=False):
        if self.worker:
            return
        self.review.run.setEnabled(False)
        self.images.run.setEnabled(False)
        self.timeline.run.setEnabled(False)
        self.exports.setEnabled(False)
        self.worker = Worker(root, split)
        self.next_step.setEnabled(False)
        for widget in (self.add_folder, self.add_zips, self.remove, self.split):
            widget.setEnabled(False)
        self.run_import.setEnabled(True)
        self.run_import.setText("Cancel scan")
        self.choose.setText("Cancel scan")
        self.browse.setText("Cancel scan")
        self.status.setText("Reading Takeout sources…" if isinstance(root, tuple) else "Scanning subfolders…")
        self.worker.progress.connect(self.progress)
        self.worker.finished.connect(self.finished)
        self.worker.start()

    def progress(self, count):
        self.status.setText(f"Scanning…  {count:,} media files found")

    def cancel(self):
        if isinstance(self.worker, (AnalysisWorker, DetectionWorker, TimelineWorker)):
            self.worker.cancelled = True
        self.worker.requestInterruption()
        self.status.setText("Cancelling…")

    def finished(self):
        worker, self.worker = self.worker, None
        worker.deleteLater()
        self.choose.setText("＋  Scan folder")
        for widget in (self.add_folder, self.add_zips, self.remove, self.split):
            widget.setEnabled(True)
        self.run_import.setText("Import sources")
        self.run_import.setEnabled(bool(self.sources.count()))
        self.timeline.run.setEnabled(bool(self.model.items))
        self.review.run.setEnabled(bool(self.model.items))
        self.images.run.setEnabled(any(item.kind == 'Photo' for item in self.model.items))
        self.exports.setEnabled(True)
        self.split.setEnabled(self.sources.count() > 1)
        self.update_step()
        result = worker.result
        if result is None:
            self.status.setText(worker.error)
            self.browse.setText("Browse files" if self.has_scan else "Choose folder")
            return
        self.has_scan = True
        imported = isinstance(result, Report)
        self.model.imported = imported
        self.metadata_filter.setCurrentIndex(0)
        self.metadata_filter.setVisible(imported)
        self.details.setVisible(imported)
        for column in (3, 4):
            self.table.setColumnHidden(column, not imported)
        self.timeline.reset(len(result.items))
        self.review.reset(len(result.items))
        self.images.reset(sum(item.kind == 'Photo' for item in result.items))
        self.model.items = result.items
        self.exports.reset(result.items, result.sources if imported else (result.root,))
        if self.pages.currentIndex() == 7:
            self.exports.sync()
        self.search.clear()
        self.kind.setCurrentIndex(0)
        self.apply_filter()
        self.browse.setText("Browse files")
        self.headline.setText("Scan complete" if result.items else "No supported media found")
        self.summary.setText(f"{result.root.name or result.root.anchor}  ·  {result.skipped:,} skipped")
        self.summary.setToolTip(str(result.root))
        summary = result.summary()
        photos, videos, size = summary
        for label_widget, value in zip(self.values, (photos + videos, photos, videos, size_text(size))):
            label_widget.setText(value if isinstance(value, str) else f"{value:,}")
        self.status.setText(f"Scan complete · {len(result.items):,} files · {result.skipped:,} skipped")
        if imported:
            counts = result.counts
            source_count = "1 source" if len(result.sources) == 1 else f"{len(result.sources)} sources"
            text = (f"{source_count} · {counts['Matched']:,} matched · "
                    f"{counts['Missing']:,} missing · {counts['Ambiguous']:,} ambiguous")
            self.summary.setText(text)
            self.summary.setToolTip("\n".join(map(str, result.sources)))
            self.report.setText(f"Last import · {text} · {len(result.issues):,} JSON issues")
            self.issues.setStringList(result.issues)
            self.status.setText(f"Import complete · {text} · {result.skipped:,} skipped"
                                + (f" · Review {len(result.issues):,} JSON issues in Import Takeout"
                                   if result.issues else ""))
            if result.items:
                self.nav.button(1).click()
        else:
            self.report.setText("Import replaces the current library after it completes.")
            self.issues.setStringList([])
        self.update_step()
        if self.history:
            try:
                self.history.record(summary, result.skipped)
                self.refresh()
            except sqlite3.Error:
                self.status.setText("Scan complete. Could not update history.")

    def closeEvent(self, event):
        if self.worker:
            self.cancel()
            self.worker.finished.connect(self.close)
            event.ignore()
        else:
            event.accept()
