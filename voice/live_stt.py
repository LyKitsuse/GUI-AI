# voice/live_stt.py
#
# IMPORTANT — this is the most experimental file in the codebase.
#
# pycord's start_recording()/stop_recording() flow is normally a
# "record everything, then get one finished callback" model, meant for
# saving clips. For live back-and-forth dialogue we instead subclass
# Sink and use write() directly as a live per-packet hook, then do our
# own silence-based turn segmentation on top of that — start_recording
# is called once when joining, and stop_recording only on leave.
#
# This assumes pycord's default sink hands write() raw 16-bit PCM at
# 48kHz stereo, which matches its documented default. If a future
# pycord version changes that, BYTES_PER_MS_STEREO_48K and the
# transcribe_pcm() call in voice/stt.py are the two places to adjust.

import asyncio
import time

import discord

import config
from voice.stt import transcribe_pcm

BYTES_PER_MS_STEREO_48K = 192  # 48000 samples/sec * 2 bytes * 2 channels / 1000 ms


class LiveSink(discord.sinks.Sink):
    """Buffers raw PCM per user as pycord streams it in."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.buffers: dict[int, bytearray] = {}
        self.last_active: dict[int, float] = {}

    def write(self, data, user):
        if user is None:
            return

        self.buffers.setdefault(user, bytearray())
        self.buffers[user].extend(data)
        self.last_active[user] = time.monotonic()

    def pop_ready_segments(self):
        """Returns [(user_id, pcm_bytes), ...] for users who've gone
        quiet long enough that their utterance is probably finished,
        clearing those buffers as it goes."""

        ready = []
        now = time.monotonic()

        for user_id, last in list(self.last_active.items()):
            buf = self.buffers.get(user_id)
            if not buf:
                continue

            silent_for = now - last
            duration_ms = len(buf) / BYTES_PER_MS_STEREO_48K

            if silent_for >= config.VC_SILENCE_SECONDS and duration_ms >= config.VC_MIN_SPEECH_MS:
                ready.append((user_id, bytes(buf)))
                self.buffers[user_id] = bytearray()

        return ready


class VoiceSession:
    """Owns the live listen -> transcribe -> respond loop for one voice
    connection."""

    def __init__(self, voice_client: discord.VoiceClient, on_utterance):
        self.voice_client = voice_client
        self.sink = LiveSink()
        self.on_utterance = on_utterance
        self._task: asyncio.Task | None = None
        self._running = False

    def start(self) -> bool:
        """Tries to start live listening. Returns True if it actually
        started, False if it couldn't — right now that's expected, since
        Discord's DAVE encryption currently breaks voice-receive upstream
        in pycord for every bot: https://github.com/Pycord-Development/pycord/issues/3139
        TTS playback is unaffected, so the voice connection is still worth keeping."""

        self._running = True

        try:
            self.voice_client.start_recording(self.sink, self._on_finished)
        except Exception as e:
            print(f"[voice] could not start listening (DAVE-related, see "
                f"https://github.com/Pycord-Development/pycord/issues/3139): {e}")
            self._running = False
            return False

        self._task = asyncio.create_task(self._monitor_loop())
        return True

    async def _on_finished(self, sink, *args):
        # Fires once, when stop_recording() runs. Real-time handling
        # already happens in _monitor_loop, so there's nothing to do here.
        pass

    async def _monitor_loop(self):
        while self._running:
            await asyncio.sleep(0.3)

            try:
                segments = self.sink.pop_ready_segments()
            except Exception as e:
                print("[voice] segment error:", e)
                continue

            for user_id, pcm in segments:
                asyncio.create_task(self._handle_segment(user_id, pcm))

    async def _handle_segment(self, user_id: int, pcm: bytes):
        loop = asyncio.get_running_loop()

        try:
            text = await loop.run_in_executor(None, transcribe_pcm, pcm)
        except Exception as e:
            print("[voice] transcription error:", e)
            return

        if not text:
            return

        try:
            await self.on_utterance(user_id, text)
        except Exception as e:
            print("[voice] on_utterance error:", e)

    def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
        try:
            self.voice_client.stop_recording()
        except Exception:
            pass
