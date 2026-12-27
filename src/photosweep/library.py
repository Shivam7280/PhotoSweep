from pathlib import Path

from .takeout import Imported

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt


def size_text(value):
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{value} B" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024


class Library(QAbstractTableModel):
    """Provide only the cells requested by the visible table."""

    def __init__(self):
        super().__init__()
        self.items = []
        self.rows = []
        self.imported = False

    def filter(self, query, kind, status="All statuses"):
        query = query.casefold().strip()
        self.beginResetModel()
        self.rows = [item for item in self.items
                     if (kind == "All media" or kind == item.kind)
                     and (status == "All statuses" or getattr(item, "status", "") == status)
                     and query in item.path.casefold()]
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 6

    def headerData(self, section, orientation, role):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return ("File name", "Type", "Size", "JSON", "Taken (UTC)",
                    "Source" if self.imported else "Folder")[section]

    def data(self, index, role):
        if not index.isValid():
            return
        item = self.rows[index.row()]
        if role == Qt.ToolTipRole:
            return item.path
        if role == Qt.DisplayRole:
            path = Path(item.path)
            status, taken = "", ""
            if isinstance(item, Imported):
                status = item.status
                if item.metadata:
                    taken = item.metadata.taken
            return (path.name, item.kind, size_text(item.size), status, taken,
                    item.source.name if isinstance(item, Imported) else str(path.parent))[index.column()]
