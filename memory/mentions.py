"""Opt-in list for who GUI is allowed to @ mention.

Separate from memory/dm_manager.py's random-DM opt-in on purpose -- being
okay with a ping inside a server conversation and being okay with GUI
randomly starting a DM are different levels of "opt in", so they're two
independent toggles (/mentionme vs /dmme).
"""
from memory.db import get_connection


def set_mention_opt_in(user_id: str, username: str, opted_in: bool):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO mention_opt_in (user_id, username, opted_in)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            username = excluded.username,
            opted_in = excluded.opted_in
        """,
        (user_id, username, int(opted_in)),
    )
    conn.commit()
    conn.close()


def is_opted_in(user_id: str) -> bool:
    conn = get_connection()
    row = conn.execute(
        "SELECT opted_in FROM mention_opt_in WHERE user_id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return bool(row and row[0])


def get_opted_in_users():
    """All opted-in (user_id, username) pairs, across every server.

    Callers should filter this down to members of the current guild
    before handing it to the chat model -- see bot.py.
    """
    conn = get_connection()
    rows = conn.execute(
        "SELECT user_id, username FROM mention_opt_in WHERE opted_in = 1"
    ).fetchall()
    conn.close()
    return rows
