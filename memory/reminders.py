import sqlite3
from datetime import datetime
from dateutil import parser as dateparser
from datetime import datetime, timedelta

DB = "memory/reminders.db"

def normalize_reminder_time(raw_time: str):
    """
    Takes whatever loose time string the model produced and
    normalizes it to 'YYYY-MM-DD HH:MM'. Returns None if it
    truly can't be parsed.
    """
    if not raw_time or not raw_time.strip():
        return None

    now = datetime.now()

    try:
        parsed = dateparser.parse(raw_time, fuzzy=True, default=now)
    except (ValueError, OverflowError):
        return None

    # If only a time was given (no date), dateutil defaults to today.
    # If that time already passed today, assume tomorrow.
    if parsed <= now and parsed.date() == now.date():
        parsed += timedelta(days=1)

    return parsed.strftime("%Y-%m-%d %H:%M")

def init_reminders():
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reminders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        message TEXT,
        remind_time TEXT,
        completed INTEGER DEFAULT 0
    )
    """)

    conn.commit()
    conn.close()



def add_reminder(user_id, message, remind_time):

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO reminders
        (user_id, message, remind_time)
        VALUES (?, ?, ?)
        """,
        (
            user_id,
            message,
            remind_time
        )
    )

    conn.commit()
    conn.close()



def get_pending_reminders():
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, user_id, message, remind_time
        FROM reminders
        WHERE completed = 0
        """
    )

    results = cursor.fetchall()
    conn.close()

    return results



def complete_reminder(reminder_id):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE reminders
        SET completed = 1
        WHERE id = ?
        """,
        (reminder_id,)
    )

    conn.commit()
    conn.close()