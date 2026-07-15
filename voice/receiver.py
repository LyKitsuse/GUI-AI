import discord.ext.voice_recv as voice_recv
import wave
import time
import os
from voice.stream import add_audio


class AudioReceiver(voice_recv.AudioSink):

    def __init__(self):
        super().__init__()

        self.buffers = {}
        self.last_activity = {}


    def wants_opus(self):
        return True


    def write(self, user, data):
        if user is None:
            return

        if not data.pcm:
            return

        print(
            "Received Opus packet:",
            len(data.opus)
        )

        add_audio(data.pcm)


    def save_recording(self, user_id):

        if user_id not in self.buffers:
            return None

        frames = self.buffers[user_id]

        if not frames:
            return None


        os.makedirs("recordings", exist_ok=True)

        filename = f"recordings/{user_id}.wav"


        with wave.open(filename, "wb") as wav:

            wav.setnchannels(2)
            wav.setsampwidth(2)
            wav.setframerate(48000)

            wav.writeframes(
                b"".join(frames)
            )


        print("Saved:", filename)

        self.buffers[user_id] = []

        return filename


    def cleanup(self):
        print("Audio receiver cleanup")