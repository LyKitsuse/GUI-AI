import sqlite3
from datetime import datetime


DB = "memory/memories.db"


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
    INSERT INTO memories
    (user_id,type,content,importance,created_at)

    VALUES (?,?,?,?,?)
    """,
    (
        user_id,
        memory_type,
        content,
        importance,
        datetime.now()
    ))

    conn.commit()
    conn.close()



def get_memories(user_id):

    conn = sqlite3.connect(DB)

    cursor = conn.cursor()

    cursor.execute("""
    SELECT content
    FROM memories
    WHERE user_id=?
    ORDER BY importance DESC
    LIMIT 10
    """,
    (user_id,))

    result = cursor.fetchall()

    conn.close()

    return [
        memory[0]
        for memory in result
    ]