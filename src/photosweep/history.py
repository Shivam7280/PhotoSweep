"""Persist counts only. Never store source names or paths."""

import sqlite3
from contextlib import closing
from pathlib import Path


class History:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS scans (
                scanned TEXT DEFAULT CURRENT_TIMESTAMP,
                photos INTEGER, videos INTEGER, bytes INTEGER, skipped INTEGER)""")

    def record(self, summary, skipped):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO scans (photos,videos,bytes,skipped) VALUES (?,?,?,?)",
                       (*summary, skipped))

    def recent(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("""SELECT datetime(scanned,'localtime'), photos, videos,
                bytes, skipped FROM scans ORDER BY rowid DESC LIMIT 100""").fetchall()

    def clear(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM scans")
