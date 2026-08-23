"""
Background loop that watches every active voice session, waits for a
user to stop talking, transcribes what they said, runs it through the
same chat pipeline text messages use, and speaks the reply back.

Started once in bot.py's on_ready:
    client.loop.create_task(stt_loop())

Deliberately does NOT import bot.py -- bot.py starts this loop, so that
would be circular. Instead it talks to the same core/memory modules
bot.py's own generate_reply() uses, so voice and text conversations stay
consistent (personality, short-term memory, long-term extraction).
"""
import asyncio
import os
import time

import config
from core.chat import ask
from core.context import build_context
from memory import short_term
from memory.pipeline import maybe_extract_memory

from voice.receiver import active_receivers
from voice.stt import transcribe_audio
from voice.player import speak

CHECK_INTERVAL = 0.5

# (guild_id, user_id) -> True while an utterance is being processed, so we
# don't kick off a second transcription for the same person before the
# first one finishes.
_processing = {}


async def stt_loop():
    while True:
        await asyncio.sleep(CHECK_INTERVAL)

        for guild_id, receiver in list(active_receivers.items()):
            for user_id in list(receiver.last_activity.keys()):

                if not receiver.has_audio(user_id):
                    continue

                silent_for = time.time() - receiver.last_activity[user_id]

                if silent_for < config.STT_SILENCE_SECONDS:
                    continue

                key = (guild_id, user_id)

                if _processing.get(key):
                    continue

                _processing[key] = True

                asyncio.create_task(
                    _handle_utterance(guild_id, receiver, user_id)
                )


async def _handle_utterance(guild_id, receiver, user_id):
    key = (guild_id, user_id)

    try:
        path = receiver.save_recording(user_id)

        if not path:
            return

        text = await asyncio.to_thread(transcribe_audio, path)

        os.remove(path)

        if not text:
            return

        print(f"[STT] {user_id}: {text}")

        member = receiver.members.get(user_id)

        reply = await asyncio.to_thread(
            _generate_voice_reply, receiver, user_id, text, member
        )

        if receiver.voice_client:
            await speak(reply, receiver.voice_client)

    except Exception as e:
        print("STT handling error:", e)

    finally:
        _processing[key] = False


def _generate_voice_reply(receiver, user_id_int, text, member) -> str:
    """Blocking work -- run via asyncio.to_thread, same rule as bot.py's
    generate_reply(): no event-loop calls from in here."""
    user_id = str(user_id_int)

    speaker = None
    location = None

    if member is not None:
        speaker = {
            "display_name": member.display_name,
            "username": str(member),
        }

        vc = receiver.voice_client
        if vc and vc.channel and vc.channel.guild:
            location = {
                "guild_name": vc.channel.guild.name,
                "channel_name": vc.channel.name,
            }

    context = build_context(user_id, text, "")

    reply = ask(
        user_id,
        text,
        context=context,
        speaker=speaker,
        location=location,
        mentionable_users=[],  # spoken replies don't @ mention
    )

    short_term.add_short_term(user_id, "user", text)
    short_term.add_short_term(user_id, "assistant", reply)
    maybe_extract_memory(user_id)

    return reply
