# memory/long_term.py
#
# Long-term facts about a user (preferences, personal facts, important
# events). DB location comes from config so it lives under data/
# consistently instead of the old mix of "memory/memories.db" vs the
# root-level "memory.db" the short-term store used.

import sqlite3
from datetime import datetime

import config

DB = config.MEMORIES_DB


def init_memory():
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS memories(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        type TEXT,
        content TEXT,
        importance INTEGER,
        created_at TEXT
    )
    """)
    conn.commit()
    conn.close()


def add_memory(user_id, memory_type, content, importance=5):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO memories (user_id, type, content, importance, created_at)
    VALUES (?, ?, ?, ?, ?)
    """, (user_id, memory_type, content, importance, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def get_memories(user_id, limit=None):
    limit = limit or config.MAX_MEMORIES_INJECTED

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT content FROM memories
    WHERE user_id = ?
    ORDER BY importance DESC, id DESC
    LIMIT ?
    """, (user_id, limit))
    result = cursor.fetchall()
    conn.close()

    return [row[0] for row in result]


def clear_memories(user_id):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM memories WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
