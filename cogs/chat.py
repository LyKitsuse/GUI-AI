"""Replies to @mentions / replies-to-GUI in servers, and to DMs from the
owner or approved DM targets. One LLM call per reply."""

import asyncio
import logging
from collections import defaultdict

import discord
from discord.ext import commands

import config
from core import images, prompt
from core.util import flatten_lines, is_owner, split_message

log = logging.getLogger("gui.chat")


class Chat(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

    # ---------- helpers ----------

    def _addressed(self, message: discord.Message) -> bool:
        if self.bot.user in message.mentions:
            return True
        ref = message.reference.resolved if message.reference else None
        return isinstance(ref, discord.Message) and ref.author == self.bot.user

    def _clean(self, message: discord.Message) -> str:
        text = message.content
        for m in message.mentions:
            replacement = "" if m == self.bot.user else f"@{m.display_name}"
            text = text.replace(f"<@{m.id}>", replacement).replace(f"<@!{m.id}>", replacement)
        return text.strip()

    @staticmethod
    def _where(message: discord.Message) -> str:
        if message.guild is None:
            return "private DM"
        return f"server '{message.guild.name}', #{getattr(message.channel, 'name', 'channel')}"

    # ---------- main listener ----------

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return
        if message.type not in (discord.MessageType.default, discord.MessageType.reply):
            return

        if message.guild is None:
            uid = message.author.id
            if not (is_owner(uid) or self.bot.dm_targets.is_target(uid)):
                await message.channel.send("my DMs are closed to you for now. ask Lykus nicely.")
                return
        elif not self._addressed(message):
            return

        attachment = images.first_image(message)
        text = self._clean(message)
        if not text and not attachment:
            text = "(pinged you without saying anything)"

        async with self._locks[message.channel.id]:  # keeps per-channel history in order
            async with message.channel.typing():
                reply = await self._respond(message, text, attachment)

        for i, chunk in enumerate(split_message(reply)):
            try:
                if i == 0 and message.guild:
                    await message.reply(chunk, mention_author=False)
                else:
                    await message.channel.send(chunk)
            except discord.HTTPException as e:
                log.warning("send failed: %s", e)
                break

        if message.guild:
            self.bot.dispatch("gui_reply", message.guild, reply)  # voice hook (future)

    # ---------- core ----------

    async def _generate(self, messages: list[dict]) -> str:
        llm = self.bot.llm
        reply = await llm.chat(messages)
        if llm.last_looped:  # stuck repeating itself: retry once, cooler
            retry = await llm.chat(messages, temperature=0.5)
            if retry and not llm.last_looped:
                reply = retry
        if not flatten_lines(reply):  # empty: retry once with more room to finish
            reply = await llm.chat(messages, max_tokens=config.CHAT_MAX_TOKENS * 2, temperature=0.6)
        return flatten_lines(reply)

    async def _respond(self, message, text: str, attachment) -> str:
        bot = self.bot
        speaker = message.author.display_name
        uid = str(message.author.id)
        cid = message.channel.id

        image_desc = ""
        if attachment:
            try:
                prepared = await images.prepare(attachment)
                if prepared:
                    image_desc = (await bot.llm.describe_image(*prepared, hint=text))[:800]
            except Exception as e:
                log.warning("vision failed: %s", e)

        memories = bot.memory.recall(uid, f"{text} {image_desc}")
        messages = prompt.build_messages(
            bot.history.messages(cid), speaker, text, self._where(message), memories, image_desc
        )

        try:
            reply = await self._generate(messages)
        except Exception as e:
            log.error("chat failed: %s", e)
            return "my brain just timed out. is LM Studio even running?"

        if not reply:  # model produced nothing twice: don't save it to history/memory
            return "blanked out on that one. say it again?"

        entry = f"{speaker}: {text}"
        if image_desc:
            entry += f" [attached image: {image_desc[:150]}]"
        bot.history.add(cid, "user", entry)
        bot.history.add(cid, "assistant", reply)
        bot.memory.observe(uid, speaker, entry, reply)
        return reply


def setup(bot):
    bot.add_cog(Chat(bot))