"""Session-only timestamp evidence selection and chronological path previews."""

from pathlib import Path
from zoneinfo import ZoneInfo, available_timezones

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QThread, QTimeZone, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QPlainTextEdit,
    QPushButton, QTableView, QVBoxLayout, QWidget,
)

from .review import caption, location
from .scanner import Cancelled
from .timeline import plan, recover


class TimelineWorker(QThread):
    progress = Signal(str)

    def __init__(self, items, camera_zone=None):
        super().__init__()
        self.items = items
        self.camera_zone = camera_zone
        self.result = None
        self.error = ""
        self.cancelled = False

    def run(self):
        try:
            self.result = recover(self.items, self.isInterruptionRequested, self.progress.emit, self.camera_zone)
        except Cancelled:
            self.error = "Timestamp recovery cancelled."
        except Exception as exc:
            self.error = f"Timestamp recovery failed ({type(exc).__name__})."


class Paths(QAbstractTableModel):
    headers = ("Proposed date", "Status", "Source file", "Preview path")

    def __init__(self):
        super().__init__()
        self.rows = []
        self.utc = False

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)

    def headerData(self, section, orientation, role):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.headers[section]

    def data(self, index, role):
        if not index.isValid() or role not in (Qt.DisplayRole, Qt.ToolTipRole):
            return
        row = self.rows[index.row()]
        if role == Qt.ToolTipRole:
            return f"{row.item.path}\n→ {row.destination}"
        date = row.displayed(self.utc).display() if row.selected else "Unknown"
        return (date, row.status, Path(row.item.path).name, row.destination)[index.column()]


class TimelineView(QWidget):
    def __init__(self):
        super().__init__()
        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(10)
        bar = QHBoxLayout()
        self.layout_choice = QComboBox()
        self.layout_choice.addItems(["Year / Month", "Year / Month / Day", "Year"])
        self.zone = QComboBox()
        self.zone.addItems(["As recorded", "UTC if known"])
        self.filter = QComboBox()
        self.filter.addItems(["All files", "Conflict", "Undated", "Estimated", "Dated", "Reviewed", "With notes"])
        for combo in (self.layout_choice, self.zone, self.filter):
            bar.addWidget(combo)
            combo.currentIndexChanged.connect(self.refresh)
        bar.addStretch()
        self.run = QPushButton("Recover dates")
        bar.addWidget(self.run)
        page.addLayout(bar)
        clocks = QHBoxLayout()
        clocks.addWidget(caption("Camera time zone"))
        self.camera = QComboBox()
        self.camera.setMinimumContentsLength(23)
        self.camera.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.camera.addItem("Unknown · no assumption", "")
        for name in sorted(available_timezones()):
            self.camera.addItem(name, name)
        local = bytes(QTimeZone.systemTimeZoneId()).decode("ascii", "ignore")
        if local == "Asia/Calcutta":
            local = "Asia/Kolkata"
        self.camera.setCurrentIndex(max(0, self.camera.findData(local)))
        self.camera.setToolTip("Select the camera clock zone for this batch. Explicit offsets stay intact.")
        self.camera.currentIndexChanged.connect(self.clock_changed)
        clocks.addWidget(self.camera)
        clocks.addWidget(caption("Applies to filenames and dates without offsets."), 1)
        page.addLayout(clocks)
        self.summary = caption("")
        page.addWidget(self.summary)
        self.model = Paths()
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setColumnWidth(0, 225)
        self.table.setColumnWidth(1, 100)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table.selectionModel().currentRowChanged.connect(self.select)
        page.addWidget(self.table, 1)
        self.choice = QComboBox()
        self.choice.activated.connect(self.choose)
        page.addWidget(self.choice)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setMaximumHeight(128)
        page.addWidget(self.detail)
        page.addWidget(caption("Preview only. Use Unknown for mixed camera zones. Resolve conflicts before exporting."))
        self.revision = 0
        self.reset(0)

    def camera_zone(self):
        name = self.camera.currentData()
        return ZoneInfo(name) if name else None

    def clock_changed(self):
        if self.entries:
            self.display([])
            self.summary.setText("Camera zone changed. Recover dates again before previewing an export.")

    def reset(self, count):
        self.run.setEnabled(bool(count))
        self.display([])
        self.summary.setText(f"Recover capture dates for all {count:,} library files." if count else
                             "Scan a folder or import Takeout first.")

    def display(self, entries):
        self.revision += 1
        self.entries = entries
        self.filter.blockSignals(True)
        self.filter.setCurrentIndex(0)
        self.filter.blockSignals(False)
        self.zone.setItemText(0, "Camera time" if entries and entries[0].camera_zone else "As recorded")
        self.refresh()

    def refresh(self, *args, keep=None):
        if self.sender() in (self.layout_choice, self.zone) or keep is not None:
            self.revision += 1
        self.choice.clear()
        self.choice.setEnabled(False)
        self.detail.clear()
        utc = self.zone.currentIndex() == 1
        ordered = plan(self.entries, self.layout_choice.currentIndex(), utc)
        category = self.filter.currentText()
        rows = [row for row in ordered if category in ("All files", row.status)
                or (category == "With notes" and row.notes)]
        self.model.beginResetModel()
        self.model.rows = rows
        self.model.utc = utc
        self.model.endResetModel()
        conflicts = sum(row.status == "Conflict" for row in ordered)
        undated = sum(row.selected is None for row in ordered)
        self.summary.setText(f"Showing {len(rows):,} of {len(ordered):,} · "
                             f"Unresolved conflicts {conflicts:,} · Undated files {undated:,}")
        if rows:
            self.table.selectRow(next((i for i, row in enumerate(rows) if row is keep), 0))

    def select(self, current, previous):
        if not current.isValid():
            return
        row = self.model.rows[current.row()]
        self.choice.clear()
        self.choice.addItem("Automatic · use first available date", None)
        lines = [location(row.item), f"Preview · {row.destination}"]
        for i, evidence in enumerate(row.evidence):
            text = f"{evidence.source} · {evidence.display()}"
            if evidence.day_only:
                text += " (day only)"
            elif not evidence.date.tzinfo:
                text += " (offset unknown)"
            self.choice.addItem(text, i)
            lines.append(text)
        self.choice.addItem("Leave undated", -1)
        self.choice.setCurrentIndex(0 if row.choice is None else self.choice.findData(row.choice))
        self.choice.setEnabled(bool(row.evidence))
        if row.conflict:
            lines.append("Sources disagree. Choose a date above or leave this file undated.")
        self.detail.setPlainText("\n".join(lines + row.notes))

    def choose(self, index):
        selected = self.table.currentIndex()
        if selected.isValid():
            row = self.model.rows[selected.row()]
            row.choice = self.choice.itemData(index)
            self.refresh(keep=row)
