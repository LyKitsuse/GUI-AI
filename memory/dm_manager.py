# memory/dm_manager.py
#
# Tracks which non-owner users are allowed to DM the bot. This existed
# in the old codebase but was never actually checked in on_message —
# bot.py now enforces it (owner always allowed; everyone else needs
# /dmaccess from the owner).

import json
from datetime import datetime
from pathlib import Path

import config


class DMManager:
    def __init__(self):
        self.file = Path(config.DM_USERS_FILE)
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

    def is_allowed(self, user_id) -> bool:
        return str(user_id) in self.users and self.users[str(user_id)]["enabled"]

    def touch(self, user_id):
        if str(user_id) in self.users:
            self.users[str(user_id)]["last_dm"] = datetime.now().isoformat()
            self.save()
