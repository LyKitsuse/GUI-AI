# voice/stt.py
#
# Local, offline STT using faster-whisper. transcribe_pcm() is blocking
# (CPU-bound) — always call it from a worker thread, never directly on
# the event loop. See voice/live_stt.py, which does exactly that.

import numpy as np
from faster_whisper import WhisperModel

import config

_model = None


def get_model() -> WhisperModel:
    global _model

    if _model is None:
        print(
            f"[stt] loading faster-whisper model '{config.WHISPER_MODEL_SIZE}' "
            f"on {config.WHISPER_DEVICE} ({config.WHISPER_COMPUTE_TYPE})..."
        )
        _model = WhisperModel(
            config.WHISPER_MODEL_SIZE,
            device=config.WHISPER_DEVICE,
            compute_type=config.WHISPER_COMPUTE_TYPE,
        )

    return _model


def _resample(audio: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    if orig_sr == target_sr or len(audio) == 0:
        return audio

    duration = len(audio) / orig_sr
    target_len = max(1, int(duration * target_sr))
    x_old = np.linspace(0, duration, num=len(audio))
    x_new = np.linspace(0, duration, num=target_len)
    return np.interp(x_new, x_old, audio).astype(np.float32)


def transcribe_pcm(pcm_bytes: bytes, sample_rate: int = 48000, channels: int = 2) -> str:
    """Transcribes raw 16-bit signed PCM audio — the format pycord's
    voice sinks hand back (48kHz, stereo, by default) — using
    faster-whisper. Blocking; run in an executor."""

    if not pcm_bytes:
        return ""

    audio = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0

    if channels == 2 and len(audio) % 2 == 0:
        audio = audio.reshape(-1, 2).mean(axis=1)

    audio = _resample(audio, sample_rate, 16000)

    model = get_model()
    segments, _ = model.transcribe(audio, language="en", vad_filter=True)

    text = " ".join(segment.text.strip() for segment in segments)
    return text.strip()
