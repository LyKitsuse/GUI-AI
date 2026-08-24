# voice/player.py
#
# Requires ffmpeg installed and on PATH — discord.FFmpegPCMAudio shells
# out to it to decode the MP3 edge-tts hands back.

import asyncio
import io

import discord

from voice.tts import synthesize


async def speak(voice_client: discord.VoiceClient, text: str):
    if not text or not voice_client or not voice_client.is_connected():
        return

    try:
        audio_bytes = await synthesize(text)
    except Exception as e:
        print("[tts] synthesis failed:", e)
        return

    if not audio_bytes:
        return

    while voice_client.is_playing():
        await asyncio.sleep(0.1)

    source = discord.FFmpegPCMAudio(io.BytesIO(audio_bytes), pipe=True)
    voice_client.play(source)

    while voice_client.is_playing():
        await asyncio.sleep(0.2)
