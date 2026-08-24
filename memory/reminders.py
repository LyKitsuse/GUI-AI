# memory/reminders.py

import sqlite3

import config

DB = config.REMINDERS_DB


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
    cursor.execute("""
        INSERT INTO reminders (user_id, message, remind_time)
        VALUES (?, ?, ?)
    """, (user_id, message, remind_time))
    conn.commit()
    conn.close()


def get_pending_reminders():
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, user_id, message, remind_time
        FROM reminders
        WHERE completed = 0
    """)
    results = cursor.fetchall()
    conn.close()
    return results


def get_reminders_by_user(user_id):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, message, remind_time
        FROM reminders
        WHERE user_id = ? AND completed = 0
        ORDER BY remind_time ASC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return rows


def complete_reminder(reminder_id):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE reminders
        SET completed = 1
        WHERE id = ?
    """, (reminder_id,))
    conn.commit()
    conn.close()


def delete_reminder(reminder_id):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
    conn.commit()
    conn.close()
