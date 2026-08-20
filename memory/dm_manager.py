"""Per-user opt-in list for GUI's random, unprompted DMs.

This existed in the original project as a plain allowlist that was never
wired into anything. It's now the backing store for the /dmme slash
command and the random_dm_loop background task in bot.py: `allow()` opts
a user in, `get_enabled_users()` is what the loop picks a random
recipient from, and `mark_dmed()` records when they were last messaged
(handy later if you want to avoid double-dipping the same person twice in
a row).

Nothing here gates *inbound* DMs -- GUI still replies to any DM she
receives, same as before. This list only controls whether she's allowed
to start one.
"""
import json
from datetime import datetime

import config


class DMManager:
    def __init__(self):
        self.file = config.DATA_DIR / "dm_users.json"
        self.users = {}
        self.load()

    def load(self):
        if self.file.exists():
            with open(self.file, "r", encoding="utf-8") as f:
                self.users = json.load(f)
        else:
            self.users = {}
            self.save()

    def save(self):
        with open(self.file, "w", encoding="utf-8") as f:
            json.dump(self.users, f, indent=4)

    def allow(self, user_id, username):
        self.users[str(user_id)] = {
            "username": username,
            "enabled": True,
            "last_dm": None,
        }
        self.save()

    def disable(self, user_id):
        if str(user_id) in self.users:
            self.users[str(user_id)]["enabled"] = False
            self.save()

    def remove(self, user_id):
        self.users.pop(str(user_id), None)
        self.save()

    def is_allowed(self, user_id):
        return str(user_id) in self.users and self.users[str(user_id)]["enabled"]

    def get_enabled_users(self):
        """user_ids currently opted in to random DMs."""
        return [uid for uid, data in self.users.items() if data.get("enabled")]

    def mark_dmed(self, user_id):
        if str(user_id) in self.users:
            self.users[str(user_id)]["last_dm"] = datetime.now().isoformat()
            self.save()
