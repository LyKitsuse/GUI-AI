import asyncio

audio_queue = asyncio.Queue()

def add_audio(chunk):
    audio_queue.put_nowait(chunk)

async def get_audio():
    return await audio_queue.get()