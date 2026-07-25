# ==============================
# Discord Imports
# ==============================

import discord
import os
from discord import app_commands
import time
import json
import random

discord.opus.load_opus(r"C:\opus\libopus.dll")
print("Opus loaded:", discord.opus.is_loaded())
print("Opus lib:", discord.opus._lib)
import time
import asyncio
from datetime import datetime

# Environment
from dotenv import load_dotenv
from ai import ask_ai
from ai import ask_ai, parse_ai_response
from config import OWNER_ID, TEST_GUILD_ID

# Web Search
from tools.search import search_web

# Memory
from memory.memory import (init_memory,add_memory,get_memories)
from memory.extractor import extract_memory
from memory.short_term import (init_short_term, add_short_term, get_short_term, get_last_message_time)
from memory.reminders import (init_reminders, add_reminder, get_pending_reminders, complete_reminder, normalize_reminder_time)
from memory.dm_manager import DMManager

# TTS and STT
import discord.ext.voice_recv as voice_recv
from voice.player import speak
from voice.receiver import AudioReceiver
from voice.stt import transcribe_audio
from voice.live_stt import stt_loop
from voice.decoder import OpusDecoder

# Initialization
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

init_reminders()
init_memory()
init_short_term()

dm_manager = DMManager()

# File Management
from study.manager import StudyManager

study_manager = StudyManager()

# Discord Client
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

decoder = OpusDecoder()

class STTSink(voice_recv.AudioSink):
    def wants_opus(self):
        return True

    def write(self, user, data):

        if len(data.opus) <= 3:
            return

        try:
            pcm = decoder.decode(data.opus)

            print(f"{user}: PCM {len(pcm)} bytes")

        except Exception as e:
            print("Decode error:", e)

    def cleanup(self):
        print("Sink cleanup")
# ==============================
# Memory Functions
# ==============================

def build_memory_context(user_id):
    memories = get_memories(user_id)

    if not memories:
        return ""

    return (
        "You remember these things about the user:\n\n"
        + "\n".join(f"- {memory}" for memory in memories)
    )


def save_conversation_memory(user_id, user_message, ai_reply):
    conversation = f"""
User:
{user_message}

Assistant:
{ai_reply}
"""

    memories = extract_memory(conversation)

    for memory in memories:
        add_memory(
            user_id,
            memory["type"],
            memory["memory"],
            memory["importance"]
        )


def save_chat_history(user_id, user_message, ai_reply):
    add_short_term(user_id, "user", user_message)
    add_short_term(user_id, "assistant", ai_reply)

    save_conversation_memory(
        user_id,
        user_message,
        ai_reply
    )

def create_prompt(user_id, message):
    long_term = build_memory_context(user_id)
    short_term = get_short_term(user_id)

    conversation = ""
    study_context = ""

    if study_manager.has_session(user_id):
        study_context = study_manager.get_context(user_id)

    if short_term:
        conversation = "\nRecent Conversation:\n"

        for role, text in short_term:
            conversation += f"\n{role}:\n{text}\n"

    return f"""
{long_term}
{conversation}
{study_context}
Current User Message:
{message}
"""


# ==============================
# Helper
# ==============================

def generate_reply(user_id, prompt, image_bytes):
    start = time.perf_counter()
    raw_reply = ask_ai(text=prompt, image_bytes=image_bytes, web_results="")
    print(f"[TIMER] ask_ai: {time.perf_counter() - start:.2f}s")

    result = parse_ai_response(raw_reply)

    reminder = result.get("reminder", {})

    if reminder.get("create") and reminder.get("message"):
        normalized_time = normalize_reminder_time(reminder.get("time", ""))

        if normalized_time:
            add_reminder(user_id, reminder.get("message", ""), normalized_time)
        else:
            print(f"Could not parse reminder time: {reminder.get('time')!r} — reminder not saved")

    search = result.get("search", {})

    if search.get("needed"):
        query = search.get("query", "")
        print("Searching:", query)
        web_results = search_web(query)

        second_raw = ask_ai(
            text=prompt,
            image_bytes=image_bytes,
            web_results=web_results
        )

        return parse_ai_response(second_raw)["reply"]

    return result["reply"]
# ==============================
# Ready
# ==============================

@client.event
async def on_ready():
    guild = discord.Object(id=TEST_GUILD_ID)

    tree.copy_global_to(guild=guild)
    await tree.sync(guild=guild)

    client.loop.create_task(reminder_loop())
    client.loop.create_task(random_dm_loop())

    print(f"Logged in as {client.user}")

    client.loop.create_task(stt_loop())


# ==============================
# Messages
# ==============================

@client.event
async def on_message(message):

    if message.author == client.user:
        return

    user_id = str(message.author.id)

    image_bytes = None

    if message.attachments:
        attachment = message.attachments[0]

        if (attachment.content_type and attachment.content_type.startswith("image/")):
            image_bytes = await attachment.read()
    
    if message.attachments:
        handled = await study_manager.process_upload(message)

        if handled:
            return
    # ==========================
    # DM
    # ==========================

    if isinstance(message.channel, discord.DMChannel):
        prompt = create_prompt(user_id,message.content)

        async with message.channel.typing():
            reply = await asyncio.to_thread(
                generate_reply,
                user_id,
                prompt,
                image_bytes
            )

        await message.channel.send(reply)

        save_chat_history(
            user_id,
            message.content,
            reply
        )

        return

    # ==========================
    # Mention
    # ==========================

    if client.user in message.mentions:

        clean_message = message.content

        for mention in message.mentions:
            clean_message = clean_message.replace(
                f"<@{mention.id}>",
                ""
            )

        clean_message = clean_message.strip()
        prompt = create_prompt(user_id,clean_message)

        async with message.channel.typing():
            reply = await asyncio.to_thread(
                generate_reply,
                user_id,
                prompt,
                image_bytes
            )

        await message.channel.send(reply)
        save_chat_history(user_id,clean_message,reply)

        return

async def monitor_voice(receiver):
    while True:
        await asyncio.sleep(0.5)

        now = time.time()

        for user_id in list(receiver.last_activity.keys()):

            last = receiver.last_activity[user_id]

            if now - last > 1.0:

                filename = receiver.save_recording(user_id)

                if filename:
                    print("Saved:", filename)

                receiver.last_activity[user_id] = 0

async def reminder_loop():
    await client.wait_until_ready()

    while not client.is_closed():
        try:
            now = datetime.now()
            reminders = get_pending_reminders()

            for reminder in reminders:
                id, user_id, message, remind_time = reminder

                try:
                    target_time = datetime.strptime(remind_time, "%Y-%m-%d %H:%M")
                except (ValueError, TypeError):
                    print(f"[Reminder {id}] Unparseable time '{remind_time}', skipping")
                    complete_reminder(id)
                    continue

                if target_time <= now:
                    try:
                        user = await client.fetch_user(int(user_id))
                        await user.send(f"🔔 Reminder:\n{message}")
                    except Exception as e:
                        print(f"[Reminder {id}] Failed to deliver to {user_id}: {e}")
                    finally:
                        complete_reminder(id)

        except Exception as e:
            print("Reminder loop error:", e)

        await asyncio.sleep(30)

# ==============================
# Random DM
# ==============================
MIN_HOURS_BETWEEN_DMS = 5
CHECK_INTERVAL_SECONDS = 600   # check every 30 minutes
DM_CHANCE_PER_CHECK = 1      # 15% chance to fire per eligible check
RECENT_CONVO_BUFFER_MINUTES = 20

async def random_dm_loop():
    await client.wait_until_ready()

    while not client.is_closed():
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)

        for user_id in dm_manager.get_enabled_users():

            last_message_time = get_last_message_time(user_id)

            if last_message_time:
                minutes_since_chat = (
                    datetime.now() - datetime.fromisoformat(last_message_time)
                ).total_seconds() / 60

                if minutes_since_chat < RECENT_CONVO_BUFFER_MINUTES:
                    continue   # they were just talking to GUI, don't interrupt
            last_dm = dm_manager.get_last_dm(user_id)

            if last_dm:
                elapsed_hours = (
                    datetime.now() - datetime.fromisoformat(last_dm)
                ).total_seconds() / 3600

                if elapsed_hours < MIN_HOURS_BETWEEN_DMS:
                    continue

            if random.random() > DM_CHANCE_PER_CHECK:
                continue

            try:
                user = await client.fetch_user(int(user_id))

                prompt = """
Randomly start a short, casual conversation, like you just thought of
the user out of nowhere. Keep it brief and natural, like a friend
randomly texting. Don't explain or mention that this is a scheduled
check-in.
"""

                raw_reply = await asyncio.to_thread(ask_ai, prompt)

                try:
                    result = json.loads(raw_reply)
                    reply = result.get("reply", raw_reply)
                except json.JSONDecodeError:
                    reply = raw_reply

                await user.send(reply)
                dm_manager.update_last_dm(user_id)

            except Exception as e:
                print("Random DM failed:", e)

# ==============================
# Slash Commands
# ==============================

@tree.command(
    name="ping",
    description="Replies with pong"
)
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong!")


@tree.command(
    name="summon",
    description="Summons the AI into your voice channel"
)
async def summon(interaction):
    await interaction.response.defer()

    if not interaction.user.voice:
        await interaction.followup.send("Join a voice channel first")
        return

    channel = interaction.user.voice.channel

    vc = await channel.connect(
        cls=voice_recv.VoiceRecvClient
    )

    print("Voice connected:", vc.is_connected())
    print("Voice recv:", isinstance(vc, voice_recv.VoiceRecvClient))

    sink = STTSink()
    vc.listen(sink)
    await interaction.followup.send("Listening")

@tree.command(
    name="dm_optin",
    description="Let GUI randomly DM you sometimes"
)
async def dm_optin(interaction: discord.Interaction):
    dm_manager.allow(interaction.user.id, str(interaction.user))

    await interaction.response.send_message(
        "kk I'll hit you up sometimes then, don't be weird about it",
        ephemeral=True
    )


@tree.command(
    name="dm_optout",
    description="Stop GUI from randomly DMing you"
)
async def dm_optout(interaction: discord.Interaction):
    dm_manager.disable(interaction.user.id)

    await interaction.response.send_message(
        "aight, I'll leave you alone",
        ephemeral=True
    )

# ==============================
# Start
# ==============================

client.run(TOKEN)