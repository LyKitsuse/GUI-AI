import asyncio
import numpy as np
import audioop

from faster_whisper import WhisperModel

from voice.stream import get_audio


model = WhisperModel(
    "base",
    device="cpu"
)


buffer = []

def convert_pcm(data):

    # Stereo -> Mono
    mono = audioop.tomono(data,2,0.5,0.5)

    # 48kHz -> 16kHz
    converted, _ = audioop.ratecv(
        mono,
        2,
        1,
        48000,
        16000,
        None
    )

    audio = np.frombuffer(
        converted,
        dtype=np.int16
    )

    audio = audio.astype(
        np.float32
    ) / 32768.0

    return audio

async def stt_loop():
    while True:
        chunk = await get_audio()
        buffer.append(chunk)

        # roughly collect a few seconds
        if len(buffer) >= 100:
            raw_audio = b"".join(buffer)
            buffer.clear()

            print("Audio segment received")

            # Step 5
            audio = convert_pcm(raw_audio)

            # Step 6 goes HERE
            segments, info = model.transcribe(audio)
            for segment in segments:
                print("User:",segment.text)