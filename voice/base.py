"""Interfaces for the future voice feature. Nothing here is wired to a
real engine yet. To build it, implement these and swap them into
cogs/voice.py.

Suggested engines (both local, both already used in the old project):
  STT: faster-whisper    TTS: piper-tts
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Awaitable, Callable

if TYPE_CHECKING:  # importing discord voice types needs PyNaCl; keep it lazy
    import discord

# Called with (discord_user_id, transcribed_text)
UtteranceCallback = Callable[[int, str], Awaitable[None]]


class TTS:
    async def speak(self, voice_client: discord.VoiceClient, text: str) -> None:
        raise NotImplementedError


class STT:
    async def start(self, voice_client: discord.VoiceClient, on_utterance: UtteranceCallback) -> bool:
        """Start listening. Return False if listening isn't possible."""
        raise NotImplementedError

    async def stop(self) -> None:
        raise NotImplementedError


class NullTTS(TTS):
    async def speak(self, voice_client, text):
        return None


class NullSTT(STT):
    async def start(self, voice_client, on_utterance):
        return False

    async def stop(self):
        return None
