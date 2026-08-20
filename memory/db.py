"""Shared sqlite connection and schema.

The original project had three separate .db files with inconsistent,
sometimes-wrong relative paths (short_term.py pointed at "memory.db" in
the working directory while memory.py and reminders.py pointed inside a
"memory/" folder). Everything now lives in one file under data/, whose
absolute path is resolved once in config.py.
"""
import sqlite3

import config


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS short_term_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            type TEXT NOT NULL,
            content TEXT NOT NULL,
            importance INTEGER DEFAULT 5,
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS mention_opt_in (
            user_id TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            opted_in INTEGER DEFAULT 0
        )
        """
    )

    conn.commit()
    conn.close()
