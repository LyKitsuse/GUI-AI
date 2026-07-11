import edge_tts
import os


async def generate_voice(text):

    filename = "voice/output.mp3"

    communicate = edge_tts.Communicate(
        text,
        voice="en-US-AriaNeural"
    )

    await communicate.save(filename)

    return filename