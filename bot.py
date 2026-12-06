"""GUI entry point. Run:  python bot.py"""

import logging

import discord

import config
from core.db import Database
from core.dm_targets import DMTargets
from core.history import History
from core.llm import LLM
from core.memory import Memory

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("gui")


class GUIBot(discord.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True  # enable "Message Content Intent" in the Dev Portal
        super().__init__(intents=intents)

        self.db = Database(config.DB_PATH)
        self.llm = LLM()
        self.history = History()
        self.memory = Memory(self.db, self.llm)
        self.dm_targets = DMTargets(self.db)

    async def on_ready(self):
        log.info("Logged in as %s (chat=%s, vision=%s)", self.user, config.CHAT_MODEL, config.VISION_MODEL)


def main():
    if not config.DISCORD_TOKEN:
        raise SystemExit("DISCORD_TOKEN is not set. Copy .env.example to .env and fill it in.")
    if not config.OWNER_ID:
        log.warning("OWNER_ID is not set: owner-only commands and owner DMs are disabled.")

    bot = GUIBot()
    for ext in ("cogs.chat", "cogs.commands", "cogs.random_dm"):
        bot.load_extension(ext)
    if config.VOICE_ENABLED:
        bot.load_extension("cogs.voice")

    bot.run(config.DISCORD_TOKEN)


if __name__ == "__main__":
    main()
