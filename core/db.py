"""One small SQLite file for everything (memories + DM targets)."""

import sqlite3
import threading


class Database:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self._lock = threading.Lock()
        self._init_schema()

    def _init_schema(self):
        with self._lock:
            self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS memories(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                content TEXT NOT NULL,
                importance INTEGER NOT NULL DEFAULT 5,
                created_at REAL NOT NULL,
                last_used REAL NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_memories_user ON memories(user_id);

            CREATE TABLE IF NOT EXISTS dm_targets(
                user_id TEXT PRIMARY KEY,
                username TEXT,
                random_dm INTEGER NOT NULL DEFAULT 1,
                added_at REAL NOT NULL,
                last_dm_at REAL NOT NULL DEFAULT 0
            );
            """)
            self.conn.commit()

    def query(self, sql: str, params=()) -> list[sqlite3.Row]:
        with self._lock:
            return self.conn.execute(sql, params).fetchall()

    def execute(self, sql: str, params=()) -> int:
        """Runs a write. Returns lastrowid for INSERTs, else rowcount."""
        with self._lock:
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur.lastrowid if sql.lstrip().upper().startswith("INSERT") else cur.rowcount
