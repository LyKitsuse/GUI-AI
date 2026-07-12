# ==============================
# Discord Imports
# ==============================

import discord
import os
from discord import app_commands

discord.opus.load_opus(
    r"C:\opus\opus.dll"
)
import time
import asyncio
from datetime import datetime

# ==============================
# Environment
# ==============================

from dotenv import load_dotenv

# ==============================
# AI Imports
# ==============================

from ai import ask_ai, should_search

# ==============================
# Web Search
# ==============================

from tools.search import search_web

# ==============================
# Memory
# ==============================

from memory.memory import (
    init_memory,
    add_memory,
    get_memories
)

from memory.extractor import extract_memory

from memory.short_term import (
    init_short_term,
    add_short_term,
    get_short_term
)

from memory.reminders import (
    init_reminders,
    add_reminder,
    get_pending_reminders,
    complete_reminder
)

from memory.reminder_extractor import extract_reminder

# ==============================
# TTS and STT
# ==============================

import discord.ext.voice_recv as voice_recv
from voice.player import speak
from voice.receiver import AudioReceiver
from voice.stt import transcribe_audio

# ==============================
# Initialization
# ==============================

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

init_reminders()
init_memory()
init_short_term()

print("Opus loaded:",discord.opus.is_loaded())

# ==============================
# Discord Client
# ==============================

intents = discord.Intents.default()

intents.message_content = True
intents.voice_states = True

client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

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

    if short_term:
        conversation = "\nRecent Conversation:\n"

        for role, text in short_term:
            conversation += f"\n{role}:\n{text}\n"

    return f"""
{long_term}

{conversation}

Current User Message:
{message}
"""


# ==============================
# Helper
# ==============================

def generate_reply(user_id, prompt, image_bytes):

    reminder = extract_reminder(prompt)

    if reminder.get("reminder"):
        add_reminder(user_id,reminder["message"],reminder["time"])
        return f"Okay! I'll remind you at {reminder['time']} about {reminder['message']}."

    web_results = ""
    decision = should_search(prompt)

    if decision["search"]:
        print("Searching:", decision["query"])
        web_results = search_web(decision["query"])

    return ask_ai(text=prompt,image_bytes=image_bytes,web_results=web_results)

# ==============================
# Ready
# ==============================

@client.event
async def on_ready():

    await tree.sync()

    client.loop.create_task(reminder_loop())

    print(f"Logged in as {client.user}")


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

        if (
            attachment.content_type
            and attachment.content_type.startswith("image/")
        ):
            image_bytes = await attachment.read()

    # ==========================
    # DM
    # ==========================

    if isinstance(message.channel, discord.DMChannel):

        prompt = create_prompt(
            user_id,
            message.content
        )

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

        prompt = create_prompt(
            user_id,
            clean_message
        )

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
            clean_message,
            reply
        )

        return

async def monitor_voice(receiver):

    while True:

        await asyncio.sleep(10)

        for user_id in list(receiver.audio_data.keys()):

            chunks = len(
                receiver.audio_data[user_id]
            )

            print(
                "Current chunks:",
                chunks
            )

            if chunks > 0:

                filename = receiver.save_user_audio(
                    user_id
                )

                if filename:

                    print(
                        "Audio saved:",
                        filename
                    )

                    text = transcribe_audio(
                        filename
                    )

                    print(
                        "User said:",
                        text
                    )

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

    vc = await channel.connect(cls=voice_recv.VoiceRecvClient)

    receiver = AudioReceiver()

    vc.listen(receiver)

    await interaction.followup.send("Listening")

@tree.command(
    name="savevoice",
    description="Save received voice"
)
async def savevoice(interaction: discord.Interaction):

    vc = interaction.guild.voice_client

    if not vc:
        await interaction.response.send_message(
            "Not connected"
        )
        return


    sink = vc.sink


    if sink:
        filename = sink.save_audio()

        await interaction.response.send_message(
            f"Saved {filename}"
        )

# ==============================
# Start
# ==============================

client.run(TOKEN)