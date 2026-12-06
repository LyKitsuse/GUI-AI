"""GUI occasionally DMs people the owner picked (/dm add).

Safeguards: only owner-chosen targets, per-user cooldown, a per-check
probability, quiet hours, one DM per check, and users can opt out with
/optout. Generation is a background LLM call, so it never delays replies."""

import logging
import random

import discord
from discord.ext import commands, tasks

import config
from core import prompt
from core.util import flatten_lines, in_quiet_hours

log = logging.getLogger("gui.random_dm")


class RandomDM(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        if config.RANDOM_DM_ENABLED and not self.tick.is_running():
            self.tick.change_interval(minutes=config.RANDOM_DM_CHECK_MINUTES)
            self.tick.start()

    def cog_unload(self):
        self.tick.cancel()

    @tasks.loop(minutes=20)
    async def tick(self):
        if in_quiet_hours():
            return
        candidates = list(self.bot.dm_targets.eligible_for_random(config.RANDOM_DM_MIN_HOURS))
        random.shuffle(candidates)
        for row in candidates:
            if random.random() < config.RANDOM_DM_CHANCE:
                ok, info = await self.send_random_dm(int(row["user_id"]))
                log.info("random DM to %s: %s", row["username"], info)
                break  # at most one per check

    @tick.before_loop
    async def _wait(self):
        await self.bot.wait_until_ready()

    @staticmethod
    def _valid(text: str) -> bool:
        return bool(text) and len(text) <= 300 and "\n" not in text

    async def send_random_dm(self, user_id: int) -> tuple[bool, str]:
        bot = self.bot
        try:
            user = await bot.fetch_user(user_id)
            dm = user.dm_channel or await user.create_dm()
        except discord.HTTPException as e:
            return False, f"couldn't open DM: {e}"

        name = user.display_name
        messages = prompt.build_random_dm_messages(
            bot.history.messages(dm.id), name, bot.memory.sample(str(user_id))
        )

        text = ""
        try:
            for temp in (0.7, 0.5):  # one retry, cooler
                text = flatten_lines(
                    await bot.llm.chat(messages, max_tokens=70, temperature=temp, background=True)
                )
                if self._valid(text) and not bot.llm.last_looped:
                    break
                text = ""
        except Exception as e:
            return False, f"LLM failed: {e}"
        if not text:
            return False, "model output was empty or degenerate, skipped"

        try:
            await dm.send(text[:1900])
        except discord.Forbidden:
            bot.dm_targets.set_random(user_id, False)
            return False, "user has DMs closed (random DMs disabled for them)"
        except discord.HTTPException as e:
            return False, f"send failed: {e}"

        bot.history.add(dm.id, "assistant", text)  # so their reply has context
        bot.dm_targets.mark_dm(user_id)
        return True, text


def setup(bot):
    bot.add_cog(RandomDM(bot))