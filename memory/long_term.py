"""Long-term memory: durable facts about a user.

Renamed from the original memory.py for clarity now that it sits next to
short_term.py. Storing is unchanged; retrieval is now paired with
memory/relevance.py so callers can filter down to what's actually
relevant instead of injecting everything into every prompt.
"""
from datetime import datetime

from memory.db import get_connection


def add_memory(user_id: str, memory_type: str, content: str, importance: int = 5):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO memories (user_id, type, content, importance, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, memory_type, content, importance, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_all_memories(user_id: str, limit: int = 25):
    """Returns (content, importance) tuples, most important first.

    This is intentionally a wide pull -- narrowing to what's relevant for
    a specific message happens in memory/relevance.py, not here.
    """
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT content, importance FROM memories
        WHERE user_id = ?
        ORDER BY importance DESC, id DESC
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()
    conn.close()
    return rows
