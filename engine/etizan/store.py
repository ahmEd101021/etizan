"""تخزين SQLite. كل زائر يعمل في غرفة مستقلة، فلا يغيّر محكّم ما يراه آخر."""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY, t INTEGER NOT NULL, touched TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions(id INTEGER PRIMARY KEY, room TEXT NOT NULL, t INTEGER NOT NULL, action TEXT NOT NULL, name TEXT NOT NULL,
  verdict TEXT NOT NULL CHECK(verdict IN ('approved','rejected')), reason TEXT NOT NULL, role TEXT NOT NULL, facts TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, room TEXT NOT NULL, decision INTEGER NOT NULL, title TEXT NOT NULL, owner TEXT NOT NULL, due REAL NOT NULL,
  done REAL, reminded INTEGER NOT NULL DEFAULT 0, escalated INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS log(id INTEGER PRIMARY KEY, room TEXT NOT NULL, t INTEGER NOT NULL, actor TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS by_room ON log(room, id);
CREATE UNIQUE INDEX IF NOT EXISTS one_verdict ON decisions(room, t, action);
"""
ROOM_DAYS = 2


class Store:
    def __init__(self, path: Path | str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.lock = threading.RLock()

    @contextmanager
    def write(self):
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try: yield self.db
            except BaseException: self.db.execute("ROLLBACK"); raise
            else: self.db.execute("COMMIT")

    def all(self, sql: str, *args) -> list[dict]:
        with self.lock: return [dict(r) for r in self.db.execute(sql, args)]

    def open_room(self, room: str, t: int) -> None:
        now = datetime.now(timezone.utc)
        with self.write() as db:
            old = [r[0] for r in db.execute("SELECT id FROM rooms WHERE julianday(?) - julianday(touched) > ?", (now.isoformat(), ROOM_DAYS))]
            for r in old: self._clear(db, r); db.execute("DELETE FROM rooms WHERE id=?", (r,))
            db.execute("INSERT INTO rooms VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET touched=excluded.touched", (room, t, now.isoformat()))

    @staticmethod
    def _clear(db, room: str) -> None:
        for table in ("decisions", "tasks", "log"): db.execute(f"DELETE FROM {table} WHERE room=?", (room,))

    def reset(self, room: str, t: int) -> None:
        with self.write() as db: self._clear(db, room); db.execute("UPDATE rooms SET t=? WHERE id=?", (t, room))

    def now(self, room: str) -> int | None:
        r = self.all("SELECT t FROM rooms WHERE id=?", room)
        return r[0]["t"] if r else None

    def note(self, db, room: str, t: int, actor: str, kind: str, text: str) -> None:
        db.execute("INSERT INTO log(room,t,actor,kind,text) VALUES(?,?,?,?,?)", (room, t, actor, kind, text))

    def decisions(self, room: str) -> list[dict]:
        rows = self.all("SELECT * FROM decisions WHERE room=? ORDER BY id DESC", room)
        for r in rows: r["facts"] = json.loads(r["facts"])
        return rows
