"""GUI AI -- Discord entry point.

Wires Discord events to the chat/vision/memory/reminder/search pipeline.
All the actual logic lives in core/, memory/, tools/, and study/ -- this
file should stay thin.
"""
import asyncio
import random
from datetime import datetime

import discord
from discord import app_commands

import config
from memory.db import init_db
from memory import short_term, mentions
from memory.dm_manager import DMManager
from memory.pipeline import maybe_extract_memory
from core.chat import ask, random_dm
from core.vision import describe_image
from core.context import build_context
from study.manager import StudyManager
from voice.setup import try_load_opus, opus_ready
from voice.receiver import AudioReceiver, active_receivers, register, unregister
from voice.live_stt import stt_loop

# ------------------------------------------------------------------
# Setup
# ------------------------------------------------------------------

init_db()
try_load_opus()

study_manager = StudyManager()
dm_manager = DMManager()

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


# ------------------------------------------------------------------
# Core reply pipeline
# ------------------------------------------------------------------

def generate_reply(
    user_id: str,
    message: str,
    image_bytes: bytes | None,
    speaker: dict,
    location: dict | None,
    mentionable_users: list,
) -> str:
    """Blocking work: run in a thread via asyncio.to_thread. Do not call
    asyncio.create_task from in here -- there's no event loop in this
    thread. Memory extraction scheduling happens in handle_message()
    instead, after this returns.
    """
    image_description = describe_image(image_bytes) if image_bytes else None

    study_context = (
        study_manager.get_context(user_id) if study_manager.has_session(user_id) else ""
    )

    context = build_context(user_id, message, study_context)

    return ask(
        user_id,
        message,
        context=context,
        image_description=image_description,
        speaker=speaker,
        location=location,
        mentionable_users=mentionable_users,
    )


def _build_speaker(message: discord.Message) -> dict:
    return {
        "display_name": message.author.display_name,
        "username": str(message.author),
    }


def _build_location_and_mentions(message: discord.Message):
    """Returns (location, mentionable_users) for the current channel.

    location is None for DMs. mentionable_users is only populated in
    guild channels, and only with opted-in users who are actually members
    of that guild.
    """
    if not message.guild:
        return None, []

    location = {
        "guild_name": message.guild.name,
        "channel_name": getattr(message.channel, "name", "unknown"),
    }

    mentionable_users = [
        (user_id, username)
        for user_id, username in mentions.get_opted_in_users()
        if message.guild.get_member(int(user_id)) is not None
    ]

    return location, mentionable_users


async def handle_message(message: discord.Message, content: str):
    user_id = str(message.author.id)

    image_bytes = None
    if message.attachments:
        attachment = message.attachments[0]

        if attachment.content_type and attachment.content_type.startswith("image/"):
            image_bytes = await attachment.read()

        if await study_manager.process_upload(message):
            return

    speaker = _build_speaker(message)
    location, mentionable_users = _build_location_and_mentions(message)

    async with message.channel.typing():
        reply = await asyncio.to_thread(
            generate_reply, user_id, content, image_bytes, speaker, location, mentionable_users
        )

    await message.channel.send(reply)

    short_term.add_short_term(user_id, "user", content)
    short_term.add_short_term(user_id, "assistant", reply)
    maybe_extract_memory(user_id)


# ------------------------------------------------------------------
# Discord events
# ------------------------------------------------------------------

@client.event
async def on_ready():
    await tree.sync()
    client.loop.create_task(random_dm_loop())

    # Watches every active voice session, transcribes speech, and
    # replies once someone stops talking. No-op until /summon connects
    # a receiver, and harmless if voice was never set up.
    client.loop.create_task(stt_loop())

    print(f"Logged in as {client.user}")


@client.event
async def on_message(message: discord.Message):
    if message.author == client.user:
        return

    if isinstance(message.channel, discord.DMChannel):
        await handle_message(message, message.content)
        return

    if client.user in message.mentions:
        clean = message.content
        for mention in message.mentions:
            clean = clean.replace(f"<@{mention.id}>", "")
        await handle_message(message, clean.strip())

async def random_dm_loop():
    """Periodically has GUI DM a random opted-in user out of the blue.

    Interval is randomized between RANDOM_DM_MIN_MINUTES and
    RANDOM_DM_MAX_MINUTES each cycle -- tuned tighter by default since
    she's typically only online a couple hours a day, so there's less
    total time for this to happen organically. Tune both in .env.
    """
    await client.wait_until_ready()

    while not client.is_closed():
        wait_minutes = random.uniform(config.RANDOM_DM_MIN_MINUTES, config.RANDOM_DM_MAX_MINUTES)
        await asyncio.sleep(wait_minutes * 60)

        candidates = dm_manager.get_enabled_users()
        if not candidates:
            continue

        user_id = random.choice(candidates)

        try:
            user = await client.fetch_user(int(user_id))
            username = dm_manager.users.get(user_id, {}).get("username", str(user))

            message = await asyncio.to_thread(random_dm, user_id, username)

            await user.send(message)
            dm_manager.mark_dmed(user_id)

            short_term.add_short_term(user_id, "assistant", message)
        except Exception as e:
            print(f"[random_dm] failed to DM {user_id}: {e}")


# ------------------------------------------------------------------
# Slash commands
# ------------------------------------------------------------------

@tree.command(name="ping", description="Replies with pong")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong!")


@tree.command(name="mentionme", description="Let GUI @ mention you in server conversations")
@app_commands.describe(enabled="Turn mentions on or off")
async def mentionme(interaction: discord.Interaction, enabled: bool):
    mentions.set_mention_opt_in(str(interaction.user.id), str(interaction.user), enabled)
    status = "on" if enabled else "off"
    await interaction.response.send_message(
        f"Mentions turned **{status}** for you.", ephemeral=True
    )


@tree.command(name="dmme", description="Let GUI randomly DM you out of the blue sometimes")
@app_commands.describe(enabled="Turn random DMs on or off")
async def dmme(interaction: discord.Interaction, enabled: bool):
    if enabled:
        dm_manager.allow(str(interaction.user.id), str(interaction.user))
    else:
        dm_manager.disable(str(interaction.user.id))

    status = "on" if enabled else "off"
    await interaction.response.send_message(
        f"Random DMs turned **{status}** for you.", ephemeral=True
    )


@tree.command(name="summon", description="Summons the AI into your voice channel")
async def summon(interaction: discord.Interaction):
    await interaction.response.defer()

    if not opus_ready():
        await interaction.followup.send(
            "Voice isn't set up yet -- set OPUS_DLL_PATH in .env first."
        )
        return

    if not interaction.user.voice:
        await interaction.followup.send("Join a voice channel first")
        return

    try:
        import discord.ext.voice_recv as voice_recv
    except ImportError:
        await interaction.followup.send("Voice extension isn't installed.")
        return

    channel = interaction.user.voice.channel
    vc = await channel.connect(cls=voice_recv.VoiceRecvClient)
    print(f"Voice connected, encryption mode: {vc.mode}")

    receiver = AudioReceiver()

    register(interaction.guild.id, receiver)
    vc.listen(receiver)  # populates receiver.voice_client internally

    await interaction.followup.send("Listening")


@tree.command(name="leave", description="Disconnects GUI-sama from voice")
async def leave(interaction: discord.Interaction):
    vc = interaction.guild.voice_client if interaction.guild else None

    if not vc:
        await interaction.response.send_message("I'm not in a voice channel")
        return

    unregister(interaction.guild.id)
    await vc.disconnect()

    await interaction.response.send_message("Left the voice channel")


@tree.command(name="savevoice", description="Save the currently buffered voice recording")
async def savevoice(interaction: discord.Interaction):
    await interaction.response.defer()

    receiver = active_receivers.get(interaction.guild.id) if interaction.guild else None

    if not receiver:
        await interaction.followup.send("I'm not listening in this server right now")
        return

    path = receiver.save_recording(interaction.user.id)

    if path:
        await interaction.followup.send(f"Saved: {path}")
    else:
        await interaction.followup.send("Nothing buffered for you yet")


# ------------------------------------------------------------------
# Start
# ------------------------------------------------------------------

if __name__ == "__main__":
    if not config.DISCORD_TOKEN:
        raise SystemExit("DISCORD_TOKEN is not set -- add it to your .env file.")
    client.run(config.DISCORD_TOKEN)
