import json
from pathlib import Path
from datetime import datetime

class DMManager:
    def __init__(self):
        self.file = Path("memory/dm_users.json")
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
            "last_dm": None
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
        return (
            str(user_id) in self.users
            and self.users[str(user_id)]["enabled"]
        )

    def update_last_dm(self, user_id):
            if str(user_id) in self.users:
                self.users[str(user_id)]["last_dm"] = datetime.now().isoformat()
                self.save()
    
    def get_last_dm(self, user_id):
        user = self.users.get(str(user_id))
    
        if not user:
            return None
    
        return user.get("last_dm")
    
    def get_enabled_users(self):
        return [
            user_id
            for user_id, data in self.users.items()
            if data.get("enabled")
        ]