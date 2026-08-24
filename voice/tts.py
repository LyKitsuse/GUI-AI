# voice/tts.py
#
# Cloud TTS via edge-tts (free, no API key, needs internet). Returns
# MP3 bytes in memory — nothing is written to disk.

import io

import edge_tts

import config


async def synthesize(text: str) -> bytes:
    if not text or not text.strip():
        return b""

    communicate = edge_tts.Communicate(text, voice=config.TTS_VOICE)

    buffer = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buffer.write(chunk["data"])

    return buffer.getvalue()
