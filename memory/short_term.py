"""Short-term memory: the rolling recent-conversation window."""
from datetime import datetime

import config
from memory.db import get_connection


def add_short_term(user_id: str, role: str, message: str):
    conn = get_connection()
    conn.execute(
        "INSERT INTO short_term_memory (user_id, role, message, timestamp) VALUES (?, ?, ?, ?)",
        (user_id, role, message, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_short_term(user_id: str, limit: int = None):
    limit = limit or config.SHORT_TERM_LIMIT

    conn = get_connection()
    rows = conn.execute(
        """
        SELECT role, message FROM short_term_memory
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()
    conn.close()

    rows.reverse()  # oldest first
    return rows


def count_since_last_extraction(user_id: str) -> int:
    """Rough pacing signal for memory.pipeline -- how many turns are stored."""
    conn = get_connection()
    (count,) = conn.execute(
        "SELECT COUNT(*) FROM short_term_memory WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    conn.close()
    return count


def trim_short_term(user_id: str, keep: int = 50):
    """Keep the table from growing forever -- short-term memory doesn't need history."""
    conn = get_connection()
    conn.execute(
        """
        DELETE FROM short_term_memory
        WHERE user_id = ? AND id NOT IN (
            SELECT id FROM short_term_memory
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
        )
        """,
        (user_id, user_id, keep),
    )
    conn.commit()
    conn.close()
