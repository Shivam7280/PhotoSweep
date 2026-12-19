import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication

from .window import Window


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PhotoSweep")
    app.setStyle("Fusion")
    data = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    window = Window(data / "history.sqlite3")
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
