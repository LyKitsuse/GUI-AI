"""
Buffers incoming voice audio per user and writes it out as WAV files so it
can be handed to the speech-to-text engine.

Also keeps a small module-level registry (`active_receivers`) so the STT
loop can find the receiver that belongs to a given guild's voice session
without bot.py having to pass it around manually.
"""
import time
import wave

import discord.ext.voice_recv as voice_recv

import config
from voice.decoder import OpusDecoder

SAMPLE_RATE = 48000
CHANNELS = 2
SAMPLE_WIDTH = 2  # 16-bit PCM


class AudioReceiver(voice_recv.AudioSink):
    def __init__(self):
        super().__init__()

        self.decoder = OpusDecoder()

        self.buffers = {}        # user_id -> bytearray of raw PCM
        self.last_activity = {}  # user_id -> time.time() of last packet
        self.members = {}        # user_id -> discord.Member, for speaker info

        # NOTE: the base AudioSink class already exposes a read-only
        # `voice_client` property, auto-populated by the library the
        # moment vc.listen(receiver) is called (see AudioReader.__init__
        # in discord-ext-voice-recv). Don't assign to it here -- it has
        # no setter. Just read `receiver.voice_client` once listening.

    def wants_opus(self):
        return True

    def write(self, user, data):
        if user is None or len(data.opus) <= 3:
            return

        user_id = user.id
        self.members[user_id] = user

        try:
            pcm = self.decoder.decode(user_id, data.opus)
        except Exception as e:
            print("Decode error:", e)
            return

        self.buffers.setdefault(user_id, bytearray())
        self.buffers[user_id].extend(pcm)
        self.last_activity[user_id] = time.time()

    def has_audio(self, user_id):
        return bool(self.buffers.get(user_id))

    def save_recording(self, user_id):
        """Flush the buffered PCM for a user out to a WAV file and clear it.
        Returns the path, or None if nothing was buffered."""
        buf = self.buffers.get(user_id)

        if not buf:
            return None

        path = config.VOICE_RECORDINGS_DIR / f"{user_id}_{int(time.time())}.wav"

        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(SAMPLE_WIDTH)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(bytes(buf))

        self.buffers[user_id] = bytearray()

        return path

    def cleanup(self):
        print("Receiver cleanup")
        self.buffers.clear()
        self.last_activity.clear()
        self.members.clear()
        self.decoder = OpusDecoder()


# guild_id -> AudioReceiver
active_receivers = {}


def register(guild_id, receiver: AudioReceiver):
    active_receivers[guild_id] = receiver


def unregister(guild_id):
    active_receivers.pop(guild_id, None)
