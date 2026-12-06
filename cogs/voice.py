"""Voice scaffold (future feature). Loaded only when VOICE_ENABLED=true.

Works today:  /join and /leave (needs PyNaCl: pip install -r requirements-voice.txt)
Hooks ready:  on_gui_reply fires after every text reply in a server, which is
              where TTS plugs in. STT plugs in at /join via self.stt.start().
Not built:    actual TTS / STT engines (see voice/base.py).

Note: pycord voice *receive* was broken by Discord's DAVE encryption at the
time of writing (Pycord-Development/pycord#3139), so STT may need a library
update first.
"""

import logging

import discord
from discord.ext import commands

from voice.base import NullSTT, NullTTS

log = logging.getLogger("gui.voice")


class Voice(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.tts = NullTTS()  # TODO: PiperTTS()
        self.stt = NullSTT()  # TODO: WhisperSTT()

    @discord.slash_command(name="join", description="Bring GUI into your voice channel", guild_only=True)
    async def join(self, ctx: discord.ApplicationContext):
        if not ctx.author.voice or not ctx.author.voice.channel:
            return await ctx.respond("Join a voice channel first.", ephemeral=True)

        channel = ctx.author.voice.channel
        await ctx.defer()
        try:
            if ctx.guild.voice_client:
                await ctx.guild.voice_client.move_to(channel)
            else:
                await channel.connect()
        except (discord.ClientException, RuntimeError) as e:
            return await ctx.followup.send(f"Couldn't join: {e}")

        # TODO: await self.stt.start(ctx.guild.voice_client, self._on_utterance)
        await ctx.followup.send(f"Joined **{channel.name}**. (Talking and listening aren't built yet.)")

    @discord.slash_command(name="leave", description="Disconnect GUI from voice", guild_only=True)
    async def leave(self, ctx: discord.ApplicationContext):
        vc = ctx.guild.voice_client
        if not vc:
            return await ctx.respond("I'm not in a voice channel.", ephemeral=True)
        await self.stt.stop()
        await vc.disconnect()
        await ctx.respond("Left the call.")

    @commands.Cog.listener("on_gui_reply")
    async def on_gui_reply(self, guild: discord.Guild, text: str):
        vc = guild.voice_client
        if vc and vc.is_connected():
            await self.tts.speak(vc, text)

    async def _on_utterance(self, user_id: int, text: str):
        """TODO (STT): run `text` through the same pipeline as Chat._respond
        (recall -> build_messages -> llm.chat), post it in a text channel,
        then self.tts.speak() the reply."""
        raise NotImplementedError


def setup(bot):
    bot.add_cog(Voice(bot))
