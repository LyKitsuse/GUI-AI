"""
Text-to-speech playback using edge-tts.

Synthesizes GUI-sama's reply to a temp mp3 and plays it into the voice
channel through ffmpeg. No API key needed -- it talks to Microsoft's
public Edge TTS service, so it does need internet access (separate from
the local LM Studio / faster-whisper pieces, which don't).
"""
import asyncio
import os
import time

import discord
import edge_tts

import config


async def speak(text: str, voice_client: discord.VoiceClient):
    """Synthesize `text` and play it through `voice_client`.

    Interrupts whatever GUI-sama is currently saying, if anything, so
    replies don't queue up and lag behind the conversation.
    """
    if not text or not voice_client or not voice_client.is_connected():
        return

    path = config.VOICE_RECORDINGS_DIR / f"tts_{int(time.time() * 1000)}.mp3"

    communicate = edge_tts.Communicate(text, config.TTS_VOICE)
    await communicate.save(str(path))

    if voice_client.is_playing():
        voice_client.stop()

    finished = asyncio.Event()

    def _after(error):
        if error:
            print("Playback error:", error)
        voice_client.loop.call_soon_threadsafe(finished.set)

    voice_client.play(discord.FFmpegPCMAudio(str(path)), after=_after)

    await finished.wait()

    try:
        os.remove(path)
    except OSError:
        pass
