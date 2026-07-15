# ==============================
# Discord Imports
# ==============================

import discord
import os
from discord import app_commands
import time
import json

discord.opus.load_opus(r"C:\opus\libopus.dll")
print("Opus loaded:", discord.opus.is_loaded())
print("Opus lib:", discord.opus._lib)
import time
import asyncio
from datetime import datetime

# Environment
from dotenv import load_dotenv
from ai import ask_ai

# Web Search
from tools.search import search_web

# Memory
from memory.memory import (init_memory,add_memory,get_memories)
from memory.extractor import extract_memory
from memory.short_term import (init_short_term,add_short_term,get_short_term)
from memory.reminders import (init_reminders,add_reminder,get_pending_reminders,complete_reminder)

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
    raw_reply = ask_ai(
        text=prompt,
        image_bytes=image_bytes,
        web_results=""
    )

    print(f"[TIMER] ask_ai: {time.perf_counter() - start:.2f}s")

    try:
        result = json.loads(raw_reply)

    except json.JSONDecodeError:
        print("Attempting JSON cleanup...")

        cleaned = raw_reply.strip()

        cleaned = cleaned.replace("```json", "")
        cleaned = cleaned.replace("```", "")

        # Replace actual newlines inside quoted strings only
        fixed = ""
        inside_string = False
        escaped = False

        for char in cleaned:

            if char == '"' and not escaped:
                inside_string = not inside_string

            if char == "\n" and inside_string:
                fixed += "\\n"
            else:
                fixed += char

            escaped = (char == "\\" and not escaped)

        try:
            result = json.loads(fixed)

        except json.JSONDecodeError:
            print("AI JSON parsing failed")
            print(fixed)
            return raw_reply


    # Handle reminder
    reminder = result.get("reminder", {})

    if reminder.get("create"):
        add_reminder(
            user_id,
            reminder.get("message", ""),
            reminder.get("time", "")
        )


    # Handle search
    search = result.get("search", {})

    if search.get("needed"):
        query = search.get("query", "")
        print("Searching:", query)
        web_results = search_web(query)
        second_reply = ask_ai(
            text=f"""
Answer the user's question using these search results:

{web_results}

User question:
{prompt}
""",
            image_bytes=image_bytes,
            web_results=""
        )

        try:
            second_result = json.loads(second_reply)
            return second_result.get("reply", second_reply)

        except json.JSONDecodeError:
            return second_reply


    return result.get("reply", raw_reply)
# ==============================
# Ready
# ==============================

@client.event
async def on_ready():
    await tree.sync()

    client.loop.create_task(reminder_loop())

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
        now = datetime.now().strftime("%H:%M")
        reminders = get_pending_reminders()

        for reminder in reminders:
            id, user_id, message, remind_time = reminder

            if remind_time == now:
                user = await client.fetch_user(int(user_id))
                await user.send(f"🔔 Reminder:\n{message}")
                complete_reminder(id)

        await asyncio.sleep(30)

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
    name="savevoice",
    description="Save voice recording"
)
async def savevoice(interaction):

    await interaction.response.send_message(
        "Saving..."
    )

    filename = receiver.save_recording(
        interaction.user.id
    )

    print(filename)

# ==============================
# Start
# ==============================

client.run(TOKEN)