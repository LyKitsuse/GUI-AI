# ==============================
# Discord Imports
# ==============================

import discord
import os
from discord import app_commands

# ==============================
# Environment
# ==============================

from dotenv import load_dotenv

# ==============================
# AI Imports
# ==============================

from ai import ask_ai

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

# ==============================
# Initialization
# ==============================

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

init_memory()
init_short_term()

# ==============================
# Discord Client
# ==============================

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)


tree = app_commands.CommandTree(client)

# ==============================
# Memory Functions
# ==============================

def build_memory_context(user_id):
    memories = get_memories(user_id)

    if not memories:
        return ""


    return """
You remember these things about the user:

""" + "\n".join(
        f"- {memory}"
        for memory in memories
    )

def save_conversation_memory(user_id,user_message,ai_reply):
    conversation = f"""
User:
{user_message}

Assistant:
{ai_reply}
"""

    memories = extract_memory(
        conversation
    )

    for memory in memories:
        add_memory(
            user_id,
            memory["type"],
            memory["memory"],
            memory["importance"]
        )

def save_chat_history(user_id, user_message, ai_reply):

    # Short-term memory
    add_short_term(
        user_id,
        "user",
        user_message
    )

    add_short_term(
        user_id,
        "assistant",
        ai_reply
    )


    # Long-term memory extraction
    save_conversation_memory(
        user_id,
        user_message,
        ai_reply
    )

def create_prompt(user_id,message):
    long_term = build_memory_context(user_id)
    short_term = get_short_term(user_id)
    conversation = ""

    if short_term:
        conversation = "\nRecent Conversation:\n"

        for role,text in short_term:
            conversation += f"""

{role}:
{text}
"""
    return f"""
{long_term}
{conversation}
Current User Message:
{message}
"""

# ==============================
# Bot Ready
# ==============================

@client.event
async def on_ready():
    await tree.sync()
    print(f"Logged in as {client.user}")

# ==============================
# Message Handler
# ==============================

@client.event
async def on_message(message):


    # Ignore itself
    if message.author == client.user:
        return

    user_id = str(
        message.author.id
    )

    # ==============================
    # Image Handling
    # ==============================

    image_bytes = None

    if message.attachments:
        attachment = message.attachments[0]

        if (attachment.content_type and attachment.content_type.startswith("image/")):
            image_bytes = await attachment.read()

    # ==============================
    # Direct Messages
    # ==============================

    if isinstance(message.channel,discord.DMChannel):
        prompt = create_prompt(user_id,message.content)

        async with message.channel.typing():
            reply = ask_ai(text=prompt,image_bytes=image_bytes)

        await message.channel.send(reply)
        save_chat_history(
            user_id,
            message.content,
            reply
        )

        save_conversation_memory(user_id,message.content,reply)
        return

    # ==============================
    # Server Mentions
    # ==============================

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
            reply = ask_ai(text=prompt,image_bytes=image_bytes)

        await message.channel.send(reply)
        save_chat_history(
            user_id,
            clean_message,
            reply
        )
        return

    # ==============================
    # Web Search
    # ==============================

    if message.content.startswith("/search"):
        query = (
            message.content
            .replace("/search", "")
            .strip()
        )

        search_results = search_web(query)
        reply = ask_ai(query,search_results)
        await message.channel.send(reply)
        save_conversation_memory(user_id,query,reply)
        
        return

# ==============================
# Slash Commands
# ==============================

@tree.command(name="ping",description="Replies with pong")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(
        "Pong!"
    )

@tree.command(name="summon",description="Summons the AI into your voice channel")
async def summon(interaction: discord.Interaction):
    if not interaction.user.voice:
        await interaction.response.send_message(
            "You need to be in a voice channel first!"
        )
        return

    voice_channel = interaction.user.voice.channel
    await voice_channel.connect()
    await interaction.response.send_message(
        f"Summoned into {voice_channel.name}!"
    )

# ==============================
# Start Bot
# ==============================

client.run(TOKEN)