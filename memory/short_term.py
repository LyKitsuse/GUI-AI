# memory/short_term.py
#
# Recent conversation turns, used to keep follow-up messages coherent.

import sqlite3
from datetime import datetime

import config

DB = config.SHORT_TERM_DB


def init_short_term():
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS short_term_memory(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        role TEXT,
        message TEXT,
        timestamp TEXT
    )
    """)
    conn.commit()
    conn.close()


def add_short_term(user_id, role, message):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO short_term_memory (user_id, role, message, timestamp)
    VALUES (?, ?, ?, ?)
    """, (user_id, role, message, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def get_short_term(user_id, limit=None):
    limit = limit or config.SHORT_TERM_LIMIT

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT role, message FROM short_term_memory
    WHERE user_id = ?
    ORDER BY id DESC
    LIMIT ?
    """, (user_id, limit))
    messages = cursor.fetchall()
    conn.close()

    messages.reverse()
    return messages


def clear_short_term(user_id):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM short_term_memory WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
