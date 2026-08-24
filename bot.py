# bot.py
#
# Migrated from discord.py to pycord (py-cord). Notable differences
# from the old codebase:
#   - discord.Bot + @bot.slash_command() instead of app_commands.CommandTree
#     (pycord auto-syncs slash commands, no manual tree.sync() dance)
#   - pycord's built-in discord.sinks handles voice-receive natively, so
#     the old discord-ext-voice-recv dependency and manual OpusDecoder
#     are gone entirely
#   - opus loading is now portable (voice/opus_loader.py) instead of a
#     hardcoded Windows path

import asyncio
from datetime import datetime

import discord
from discord.ext import tasks

import config
from voice.opus_loader import ensure_opus_loaded

ensure_opus_loaded()

from ai.chat import ask_ai
from ai.vision import describe_image
from core.context import build_vc_awareness
from core.prompt_builder import create_prompt, create_voice_prompt, save_chat_history
from memory.dm_manager import DMManager
from memory.long_term import clear_memories, init_memory
from memory.reminders import (
    add_reminder,
    complete_reminder,
    delete_reminder,
    get_pending_reminders,
    get_reminders_by_user,
    init_reminders,
)
from memory.short_term import clear_short_term, init_short_term
from study.manager import StudyManager
from tools.search import search_web
from voice.live_stt import VoiceSession
from voice.player import speak

# ==============================
# Initialization
# ==============================

init_reminders()
init_memory()
init_short_term()

dm_manager = DMManager()
study_manager = StudyManager()

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
intents.members = True  # needed for VC-occupant awareness; enable in the Dev Portal too

bot = discord.Bot(intents=intents)

voice_sessions: dict[int, VoiceSession] = {}
turn_counts: dict[str, int] = {}


# ==============================
# Helpers
# ==============================

def is_owner(user_id: int) -> bool:
    return bool(config.OWNER_ID) and user_id == config.OWNER_ID


def clean_mentions(message: discord.Message) -> str:
    text = message.content
    for mention in message.mentions:
        text = text.replace(f"<@{mention.id}>", "").replace(f"<@!{mention.id}>", "")
    return text.strip()


async def generate_reply(user_id: str, message: discord.Message, clean_text: str, image_bytes: bytes | None) -> str:
    image_description = ""

    if image_bytes:
        try:
            image_description = await asyncio.to_thread(describe_image, image_bytes, clean_text)
        except Exception as e:
            print("[vision] error:", e)

    prompt = create_prompt(user_id, message, clean_text, study_manager, image_description)
    result = await asyncio.to_thread(ask_ai, prompt)

    reminder = result.get("reminder", {})
    if reminder.get("create"):
        add_reminder(user_id, reminder.get("message", ""), reminder.get("time", ""))

    search = result.get("search", {})
    if search.get("needed"):
        query = search.get("query", "")
        print("[search] querying:", query)
        web_results = await asyncio.to_thread(search_web, query)

        followup_prompt = f"""Answer the user's question using these search results.

Search Results:
{web_results}

{prompt}
"""
        result = await asyncio.to_thread(ask_ai, followup_prompt)

    return result.get("reply", "...my brain glitched, try again?")


# ==============================
# Events
# ==============================

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    if not reminder_loop.is_running():
        reminder_loop.start()


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    user_id = str(message.author.id)

    image_bytes = None
    if message.attachments:
        attachment = message.attachments[0]
        if attachment.content_type and attachment.content_type.startswith("image/"):
            image_bytes = await attachment.read()

        handled = await study_manager.process_upload(message)
        if handled:
            return

    is_dm = isinstance(message.channel, discord.DMChannel)
    is_mention = bot.user in message.mentions

    if not is_dm and not is_mention:
        return

    if is_dm and not is_owner(message.author.id) and not dm_manager.is_allowed(message.author.id):
        await message.channel.send("I don't have DMs open for you yet. Ask Lykus to enable it.")
        return

    clean_text = clean_mentions(message) if is_mention else message.content

    async with message.channel.typing():
        reply = await generate_reply(user_id, message, clean_text, image_bytes)

    if reply.strip() == "Filtered":
        await message.channel.send("...yeah I'm not touching that one.")
        return

    await message.channel.send(reply[:2000])

    if is_mention and message.guild and message.guild.voice_client and message.guild.voice_client.is_connected():
        asyncio.create_task(speak(message.guild.voice_client, reply))

    if is_dm:
        dm_manager.touch(message.author.id)

    turn_counts[user_id] = turn_counts.get(user_id, 0) + 1
    save_chat_history(user_id, clean_text, reply, turn_counts[user_id])


# ==============================
# Background tasks
# ==============================

@tasks.loop(seconds=30)
async def reminder_loop():
    now = datetime.now().strftime("%H:%M")
    reminders = get_pending_reminders()

    for reminder_id, user_id, msg, remind_time in reminders:
        if remind_time == now:
            try:
                user = await bot.fetch_user(int(user_id))
                await user.send(f"🔔 Reminder: {msg}")
            except Exception as e:
                print("[reminder] failed to DM:", e)
            complete_reminder(reminder_id)


# ==============================
# Slash Commands
# ==============================

@bot.slash_command(name="ping", description="Check if GUI is online")
async def ping(ctx: discord.ApplicationContext):
    await ctx.respond("Pong.")


@bot.slash_command(name="summon", description="Bring GUI into your voice channel to listen and talk")
async def summon(ctx: discord.ApplicationContext):
    await ctx.defer()

    if not ctx.author.voice:
        await ctx.followup.send("Join a voice channel first.")
        return

    channel = ctx.author.voice.channel
    voice_client = await channel.connect()

    async def on_utterance(user_id: int, text: str):
        member = channel.guild.get_member(user_id)
        display_name = member.display_name if member else str(user_id)
        uid = str(user_id)

        vc_context = build_vc_awareness(channel)
        prompt = create_voice_prompt(uid, vc_context, text)

        result = await asyncio.to_thread(ask_ai, prompt)
        reply = result.get("reply", "")

        if not reply or reply.strip() == "Filtered":
            return

        await ctx.channel.send(f"🎙️ **{display_name}:** {text}\n**GUI:** {reply}")
        await speak(voice_client, reply)

        turn_counts[uid] = turn_counts.get(uid, 0) + 1
        save_chat_history(uid, f"[voice] {text}", reply, turn_counts[uid])

        session = VoiceSession(voice_client, on_utterance)
        listening = session.start()
        voice_sessions[ctx.guild.id] = session

        if listening:
            await ctx.followup.send(f"Joined **{channel.name}**. I'm listening.")
        else:
            await ctx.followup.send(
                f"Joined **{channel.name}**, but I can't actually hear anyone in here right now — "
                "Discord's new voice encryption (DAVE) currently breaks live voice listening for "
                "bots in general, pycord included. Tracking it here: "
                "https://github.com/Pycord-Development/pycord/issues/3139\n"
                "I can still talk out loud if you @ mention me in text while I'm in the call."
            )


@bot.slash_command(name="leave", description="Disconnect GUI from voice")
async def leave(ctx: discord.ApplicationContext):
    session = voice_sessions.pop(ctx.guild.id, None)
    if session:
        session.stop()

    if ctx.voice_client:
        await ctx.voice_client.disconnect()

    await ctx.respond("Left the call.")


@bot.slash_command(name="search", description="Search the web and get an answer")
async def search(ctx: discord.ApplicationContext, query: str):
    await ctx.defer()

    web_results = await asyncio.to_thread(search_web, query)
    prompt = f"""Answer using these search results.

Search Results:
{web_results}

User question:
{query}
"""
    result = await asyncio.to_thread(ask_ai, prompt)
    await ctx.followup.send(result.get("reply", "Couldn't find anything useful.")[:2000])


@bot.slash_command(name="forget", description="Clear what GUI remembers about you")
async def forget(ctx: discord.ApplicationContext):
    user_id = str(ctx.author.id)
    clear_memories(user_id)
    clear_short_term(user_id)
    await ctx.respond("Alright, wiped what I remembered about you.")


@bot.slash_command(name="reminders", description="List your pending reminders")
async def reminders_cmd(ctx: discord.ApplicationContext):
    rows = get_reminders_by_user(str(ctx.author.id))

    if not rows:
        await ctx.respond("You don't have any reminders set.")
        return

    lines = [f"`#{r_id}` {r_time} — {r_msg}" for r_id, r_msg, r_time in rows]
    await ctx.respond("\n".join(lines)[:2000])


@bot.slash_command(name="cancelreminder", description="Cancel one of your reminders")
async def cancel_reminder_cmd(ctx: discord.ApplicationContext, reminder_id: int):
    rows = get_reminders_by_user(str(ctx.author.id))

    if not any(r_id == reminder_id for r_id, _, _ in rows):
        await ctx.respond("Couldn't find that reminder under your name.")
        return

    delete_reminder(reminder_id)
    await ctx.respond(f"Cancelled reminder `#{reminder_id}`.")


@bot.slash_command(name="dmaccess", description="[Owner] Allow or revoke a user's DM access")
async def dmaccess(ctx: discord.ApplicationContext, user: discord.User, allow: bool):
    if not is_owner(ctx.author.id):
        await ctx.respond("Only Lykus can do that.", ephemeral=True)
        return

    if allow:
        dm_manager.allow(user.id, str(user))
        await ctx.respond(f"{user} can now DM me.")
    else:
        dm_manager.disable(user.id)
        await ctx.respond(f"{user} can no longer DM me.")


# ==============================
# Start
# ==============================

if __name__ == "__main__":
    if not config.DISCORD_TOKEN:
        raise SystemExit("DISCORD_TOKEN is not set. Check your .env file.")

    bot.run(config.DISCORD_TOKEN)
