# voice/player.py
#
# Requires ffmpeg installed and on PATH — discord.FFmpegPCMAudio shells
# out to it to resample Piper's WAV to Discord's 48kHz stereo PCM.
# Audio is written to a temp file rather than piped: BytesIO stdin is
# unreliable with ffmpeg on Windows and often plays silence.

import asyncio
import uuid

import discord

import config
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

    wav_path = config.TEMP_DIR / f"tts_{uuid.uuid4().hex}.wav"
    wav_path.write_bytes(audio_bytes)

    loop = asyncio.get_running_loop()
    done = asyncio.Event()

    def after_play(error):
        if error:
            print("[tts] playback error:", error)
        loop.call_soon_threadsafe(done.set)

    try:
        source = discord.FFmpegPCMAudio(str(wav_path))
        voice_client.play(source, after=after_play)
        await done.wait()
    finally:
        try:
            wav_path.unlink(missing_ok=True)
        except OSError:
            pass
