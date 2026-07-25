import sqlite3
from datetime import datetime


DB = "memory.db"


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
    
def get_last_message_time(user_id):

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT timestamp

    FROM short_term_memory

    WHERE user_id=?

    ORDER BY id DESC

    LIMIT 1
    """,
    (user_id,))

    row = cursor.fetchone()

    conn.close()

    if not row:
        return None

    return row[0]


def add_short_term(user_id, role, message):

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO short_term_memory
    (
        user_id,
        role,
        message,
        timestamp
    )

    VALUES (?,?,?,?)
    """,
    (
        user_id,
        role,
        message,
        datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()



def get_short_term(user_id, limit=10):

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()


    cursor.execute("""
    SELECT role,message

    FROM short_term_memory

    WHERE user_id=?

    ORDER BY id DESC

    LIMIT ?

    """,
    (
        user_id,
        limit
    ))


    messages = cursor.fetchall()

    conn.close()


    # Reverse so oldest appears first
    messages.reverse()

    return messages