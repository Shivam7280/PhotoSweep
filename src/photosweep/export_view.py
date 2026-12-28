"""Review account assignments before writing any local media."""

from decimal import Decimal, InvalidOperation
from pathlib import Path

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QThread, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QFileDialog, QHBoxLayout, QHeaderView, QMessageBox, QPushButton,
    QTableView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .export import Account, collection, distribute, export, redundant_copies, verify
from .library import size_text
from .review import caption
from .scanner import Cancelled


def file_count(count):
    return "1 file" if count == 1 else f"{count:,} files"


class ExportWorker(QThread):
    progress = Signal(str)

    def __init__(self, batches=(), sources=(), verify_root=None, *, verify_roots=()):
        super().__init__()
        self.batches = batches
        self.sources = sources
        self.verify_roots = tuple(verify_roots) or ((verify_root,) if verify_root else ())
        self.result = None
        self.error = ""

    def check(self):
        if self.isInterruptionRequested():
            raise Cancelled

    def run(self):
        try:
            if self.verify_roots:
                count = sum(verify(root, self.check, self.progress.emit) for root in self.verify_roots)
                scope = "the manifest" if len(self.verify_roots) == 1 else f"{len(self.verify_roots)} manifests"
                self.result = f"Verified {file_count(count)} against {scope}."
            else:
                roots = export(self.batches, self.sources, self.check, self.progress.emit)
                count = sum(len(b.files) for b in self.batches)
                noun = "folder" if len(roots) == 1 else "folders"
                self.result = f"Exported and verified {file_count(count)} in {len(roots)} account {noun}."
        except Cancelled:
            self.error = "Verification cancelled." if self.verify_roots else "Export cancelled."
        except Exception as exc:
            self.error = f"{type(exc).__name__} · {exc}"
        if self.error and not self.verify_roots:
            self.error += " Any .incomplete folders are unfinished. Review them before retrying."


class Selection(QAbstractTableModel):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.files = []
        self.excluded = set()
        self.automatic = set()
        self.assignments = {}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.files)

    def columnCount(self, parent=QModelIndex()):
        return 5

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return ("Include", "Account", "Media path", "Size", "Date status")[section]

    def flags(self, index):
        flags = super().flags(index)
        return flags | Qt.ItemIsUserCheckable if index.column() == 0 else flags

    def data(self, index, role):
        if not index.isValid():
            return
        f = self.files[index.row()]
        if role == Qt.CheckStateRole and index.column() == 0:
            return Qt.Unchecked if f.item in self.excluded else Qt.Checked
        if role == Qt.ToolTipRole:
            return f"{f.item.path}\n{f.status} · {f.date}"
        if role == Qt.DisplayRole:
            account = "Excluded" if f.item in self.excluded else self.assignments.get(f.item, "—")
            return ("", account, f.relative, size_text(f.item.size), f.status)[index.column()]

    def setData(self, index, value, role):
        if role != Qt.CheckStateRole or index.column() != 0 or not index.isValid():
            return False
        item = self.files[index.row()].item
        self.automatic.discard(item)
        if Qt.CheckState(value) == Qt.Checked:
            self.excluded.discard(item)
        else:
            self.excluded.add(item)
        self.changed.emit()
        return True

    def update_rows(self):
        if self.files:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.files) - 1, 4))


class ExportView(QWidget):
    requested = Signal(object)

    def __init__(self, timeline, review):
        super().__init__()
        self.timeline = timeline
        self.review = review
        self.items = []
        self.sources = ()
        self.batches = ()
        self.last_roots = ()
        self.model = Selection()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(9)
        layout.addWidget(caption("Choose local folders and enter available GB for each account. "
                                 "PhotoSweep does not sign in or upload."))
        self.controls = QWidget()
        body = QVBoxLayout(self.controls)
        body.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.controls, 1)
        top = QHBoxLayout()
        self.add = self.action(top, "Add account", self.pick_folder)
        self.action(top, "Remove selected", self.remove_account)
        top.addStretch()
        self.recheck = self.action(top, "Verify last export", self.verify_last)
        self.recheck.setEnabled(False)
        self.action(top, "Verify folder", self.verify_folder)
        body.addLayout(top)
        self.accounts = QTableWidget(0, 4)
        self.accounts.setHorizontalHeaderLabels(["Label", "Free GB", "Files · Size · Used", "Destination"])
        self.accounts.verticalHeader().hide()
        self.accounts.setTextElideMode(Qt.ElideMiddle)
        self.accounts.setColumnWidth(0, 120)
        self.accounts.setColumnWidth(1, 95)
        self.accounts.setColumnWidth(2, 208)
        self.accounts.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.accounts.setMaximumHeight(130)
        self.accounts.setMinimumHeight(100)
        self.accounts.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.accounts.setSelectionMode(QAbstractItemView.SingleSelection)
        self.accounts.cellChanged.connect(self.account_changed)
        body.addWidget(self.accounts)
        actions = QHBoxLayout()
        self.action(actions, "Include all", self.include_all)
        self.skip = self.action(actions, "Skip exact copies", self.skip_copies)
        actions.addStretch()
        self.restore_times = QCheckBox("Set copy times")
        self.restore_times.setToolTip(
            "Use the recovered capture time as the new copy's modification time. "
            "Only dated or reviewed times with a known UTC offset qualify.")
        self.restore_times.toggled.connect(self.invalidate)
        actions.addWidget(self.restore_times)
        self.embed_dates = QCheckBox("Fill missing dates")
        self.embed_dates.setToolTip(
            "Opt in to missing EXIF on plain JPEGs and empty creation fields in supported MP4/MOV files. "
            "Only new copies change. Existing metadata is preserved.")
        self.embed_dates.toggled.connect(self.invalidate)
        actions.addWidget(self.embed_dates)
        self.preview = self.action(actions, "Preview split", self.allocate)
        body.addLayout(actions)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setColumnWidth(0, 75)
        self.table.setColumnWidth(1, 108)
        self.table.setColumnWidth(3, 95)
        self.table.setColumnWidth(4, 108)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        body.addWidget(self.table, 1)
        self.message = caption("")
        layout.addWidget(self.message)
        self.run = QPushButton("Export and verify")
        self.run.clicked.connect(self.confirm)
        layout.addWidget(self.run, 0, Qt.AlignRight)
        self.model.changed.connect(self.invalidate)
        self.reset([], ())

    def action(self, layout, text, callback):
        control = QPushButton(text)
        control.setObjectName("secondary")
        control.clicked.connect(callback)
        layout.addWidget(control)
        return control

    def reset(self, items, sources):
        self.items = items
        self.sources = sources
        self.restore_times.setChecked(False)
        self.embed_dates.setChecked(False)
        self.snapshot_key = None
        self.model.excluded.clear()
        self.model.automatic.clear()
        self.model.beginResetModel()
        self.model.files = []
        self.model.endResetModel()
        self.invalidate()

    def sync(self):
        self.restore_times.setEnabled(bool(self.timeline.entries))
        self.embed_dates.setEnabled(bool(self.timeline.entries))
        self.skip.setEnabled(bool(self.review.result.exact))
        state = (self.timeline.revision, self.timeline.layout_choice.currentIndex(),
                 self.timeline.model.utc, self.restore_times.isChecked(), self.embed_dates.isChecked())
        if self.snapshot_key == state:
            return False
        if self.snapshot_key and self.snapshot_key[0] != state[0]:
            # Revisit automatic exclusions if the user recovers or revises dates.
            self.model.excluded.difference_update(self.model.automatic)
            self.model.automatic.clear()
            self.invalidate()
        self.snapshot_key = state
        files = collection(self.items, self.timeline.entries, self.timeline.model.utc,
                           restore_times=self.restore_times.isChecked(),
                           embed_dates=self.embed_dates.isChecked())
        if files != self.model.files:
            self.model.beginResetModel()
            self.model.files = files
            self.model.endResetModel()
            self.invalidate()
            return True
        return False

    def pick_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select local staging destination", "", QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
        if folder:
            self.add_account(Path(folder))
            self.accounts.editItem(self.accounts.item(self.accounts.rowCount() - 1, 1))

    def add_account(self, folder, capacity=""):
        row = self.accounts.rowCount()
        self.accounts.blockSignals(True)
        existing = {self.accounts.item(i, 0).text() for i in range(row)}
        number = next(i for i in range(1, row + 2) if f"Account {i}" not in existing)
        self.accounts.insertRow(row)
        for column, text in enumerate((f"Account {number}", capacity, "—", str(folder))):
            cell = QTableWidgetItem(text)
            if column >= 2:
                cell.setFlags(cell.flags() & ~Qt.ItemIsEditable)
            cell.setToolTip(text)
            self.accounts.setItem(row, column, cell)
        self.accounts.blockSignals(False)
        self.invalidate()

    def account_changed(self, row, column):
        if column in (0, 1):
            cell = self.accounts.item(row, column)
            if cell.toolTip() != cell.text():
                self.accounts.blockSignals(True)
                cell.setToolTip(cell.text())
                self.accounts.blockSignals(False)
            self.invalidate()

    def remove_account(self):
        row = self.accounts.currentRow()
        if row >= 0:
            self.accounts.removeRow(row)
            self.invalidate()

    def read_accounts(self):
        accounts = []
        for row in range(self.accounts.rowCount()):
            label, quota, _, folder = (self.accounts.item(row, i).text().strip() for i in range(4))
            try:
                value = Decimal(quota)
                if not value.is_finite() or not 0 < value <= 1_000_000_000:
                    raise InvalidOperation
                capacity = int(value * 1_000_000_000)
                if capacity < 1:
                    raise InvalidOperation
            except InvalidOperation:
                raise ValueError(f"Row {row + 1} · Enter positive free GB using a decimal point (at least one byte).") from None
            accounts.append(Account(label, Path(folder), capacity))
        return accounts

    def include_all(self):
        self.model.excluded.clear()
        self.model.automatic.clear()
        self.invalidate()

    def skip_copies(self):
        self.sync()
        skip, held = redundant_copies(self.review.result.exact, self.model.excluded, self.timeline.entries)
        self.model.excluded.update(skip)
        self.model.automatic.update(skip)
        self.invalidate()
        if held:
            self.message.setText(self.message.text() +
                                 f" · Review {held:,} groups with uncertain or differing dates")

    def invalidate(self, *args):
        self.batches = ()
        self.run.setEnabled(False)
        self.model.assignments.clear()
        self.model.update_rows()
        self.accounts.blockSignals(True)
        for row in range(self.accounts.rowCount()):
            self.accounts.item(row, 2).setText("—")
            self.accounts.item(row, 2).setToolTip("")
        self.accounts.blockSignals(False)
        count = len(self.items) - len(self.model.excluded)
        layout = "Timeline paths" if self.timeline.entries else "Flat folders · Run Timeline for dated paths"
        summary = f"{count:,} of {len(self.items):,} selected · {layout}"
        if self.model.automatic:
            summary += f" · Exact copies skipped {size_text(sum(m.size for m in self.model.automatic))}"
        self.message.setText(summary)

    def allocate(self):
        self.sync()
        self.invalidate()
        files = [f for f in self.model.files if f.item not in self.model.excluded]
        try:
            self.batches = distribute(files, self.read_accounts())
        except ValueError as exc:
            self.message.setText(str(exc))
            return
        self.accounts.blockSignals(True)
        for i, batch in enumerate(self.batches):
            cell = self.accounts.item(i, 2)
            used = batch.size / batch.account.capacity
            cell.setText(f"{len(batch.files):,} · {size_text(batch.size)} · {used:.1%}")
            space = size_text(batch.account.capacity - batch.size)
            cell.setToolTip(f"{space} remaining\n{batch.root}" if batch.files else "No files assigned")
            self.model.assignments.update((f.item, batch.account.label) for f in batch.files)
        self.accounts.blockSignals(False)
        self.model.update_rows()
        conflicts = sum(f.status == "Conflict" for f in files)
        self.message.setText(f"{len(files):,} selected · {size_text(sum(f.item.size for f in files))} · "
                             f"{len(self.model.excluded):,} excluded · Date conflicts {conflicts:,}")
        if self.restore_times.isChecked() and self.timeline.entries:
            eligible = sum(f.modified_ns is not None for f in files)
            self.message.setText(self.message.text() + f" · Set copy times {eligible:,}/{len(files):,}")
        if self.model.automatic:
            saved = size_text(sum(m.size for m in self.model.automatic))
            self.message.setText(self.message.text() + f" · Copies skipped {saved}")
        if self.embed_dates.isChecked() and self.timeline.entries:
            count = sum(f.embed is not None for f in files)
            self.message.setText(self.message.text() + f" · Check embedded dates {count:,}/{len(files):,}")
        self.run.setEnabled(True)

    def confirm(self):
        if self.sync() or not self.batches:
            return
        lines = [f"{b.account.label} · {file_count(len(b.files))} · {size_text(b.size)}\n{b.root}"
                 for b in self.batches if b.files]
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Confirm local export")
        dialog.setTextFormat(Qt.PlainText)
        dialog.setText("Copy and verify these collections?\n\n" + "\n\n".join(lines))
        details = "Each folder includes Media and a checksum manifest. A connected sync client may upload files placed in its folders."
        if self.restore_times.isChecked() and self.timeline.entries:
            files = [f for batch in self.batches for f in batch.files]
            eligible = sum(f.modified_ns is not None for f in files)
            if len(files) == 1:
                timing = ("Set the copy’s modification time to its capture time." if eligible else
                          "No precise capture time is available. The copy keeps its export time.")
            else:
                timing = (f"Set the modification time of {eligible:,} of {len(files):,} copies to their capture time. "
                          "Other copies keep their export time.")
            details += f"\n\n{timing}"
            if not self.embed_dates.isChecked():
                details += " Embedded metadata stays unchanged."
        if self.embed_dates.isChecked() and self.timeline.entries:
            details += ("\n\nFill missing capture dates on eligible JPEG and video copies only. "
                        "This can change file bytes. No re-encoding. Existing tags stay intact. "
                        "Check the capture result in each manifest before uploading.")
        dialog.setInformativeText(details)
        dialog.setStandardButtons(QMessageBox.Yes | QMessageBox.Cancel)
        dialog.setDefaultButton(QMessageBox.Cancel)
        if dialog.exec() == QMessageBox.Yes:
            self.requested.emit(ExportWorker(self.batches, self.sources))

    def remember_export(self, batches):
        for batch in batches:
            self.model.assignments.update((f.item, batch.account.label) for f in batch.files)
        self.last_roots = tuple(b.root for b in batches if b.files)
        self.recheck.setEnabled(bool(self.last_roots))
        self.recheck.setToolTip("\n".join(map(str, self.last_roots)))

    def verify_last(self):
        if self.last_roots:
            self.requested.emit(ExportWorker(verify_roots=self.last_roots))

    def verify_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Select a PhotoSweep folder containing manifest.jsonl", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks)
        if folder:
            self.requested.emit(ExportWorker(verify_root=Path(folder)))
