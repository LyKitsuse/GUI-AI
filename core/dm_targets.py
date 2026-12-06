"""People the owner has approved. Targets can DM GUI, and (unless opted
out) may receive random DMs from her."""

import time

from core.db import Database


class DMTargets:
    def __init__(self, db: Database):
        self.db = db

    def add(self, user_id: int, username: str, random_dm: bool = True):
        self.db.execute(
            """INSERT INTO dm_targets (user_id, username, random_dm, added_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(user_id) DO UPDATE SET username=excluded.username,
                                                  random_dm=excluded.random_dm""",
            (str(user_id), username, int(random_dm), time.time()),
        )

    def remove(self, user_id: int) -> bool:
        return self.db.execute("DELETE FROM dm_targets WHERE user_id=?", (str(user_id),)) > 0

    def is_target(self, user_id: int) -> bool:
        return bool(self.db.query("SELECT 1 FROM dm_targets WHERE user_id=?", (str(user_id),)))

    def set_random(self, user_id: int, enabled: bool) -> bool:
        return self.db.execute(
            "UPDATE dm_targets SET random_dm=? WHERE user_id=?", (int(enabled), str(user_id))
        ) > 0

    def all(self):
        return self.db.query("SELECT * FROM dm_targets ORDER BY added_at")

    def eligible_for_random(self, min_hours: float):
        cutoff = time.time() - min_hours * 3600
        return self.db.query(
            "SELECT * FROM dm_targets WHERE random_dm=1 AND last_dm_at < ?", (cutoff,)
        )

    def mark_dm(self, user_id: int):
        self.db.execute(
            "UPDATE dm_targets SET last_dm_at=? WHERE user_id=?", (time.time(), str(user_id))
        )
