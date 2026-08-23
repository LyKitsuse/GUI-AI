"""Shared sqlite connection and schema.

The original project had three separate .db files with inconsistent,
sometimes-wrong relative paths. Everything now lives in one file under
data/, whose absolute path is resolved once in config.py.

No short_term_memory table: raw conversation history injection was
removed (it caused local-model repetition loops -- see core/context.py).
No reminders table: the reminder feature was removed at the user's
request.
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
