# voice/tts.py
#
# Local, offline TTS via Piper — swapped in from edge-tts for a much
# wider voice catalog (https://rhasspy.github.io/piper-samples/) and
# zero per-request network calls after the first download.
#
# Voices are fetched with piper.download_voices (Hugging Face, with
# ?download=true) rather than a hand-rolled URL — the v1.0.0 layout
# without that query param often saves an HTML error page as .onnx.
#
# Note: Piper has no pitch parameter — only length_scale (speed),
# volume, and noise_scale/noise_w_scale (variation).

import asyncio
import io
import wave
from pathlib import Path

from piper import PiperVoice, SynthesisConfig
from piper.download_voices import download_voice

import config

_voice: PiperVoice | None = None


def _load_voice() -> PiperVoice:
    global _voice

    if _voice is not None:
        return _voice

    model_dir = Path(config.PIPER_MODEL_DIR)
    model_path = model_dir / f"{config.PIPER_VOICE}.onnx"

    if not model_path.exists() or model_path.stat().st_size == 0:
        print(f"[tts] voice '{config.PIPER_VOICE}' not found locally, downloading...")
        try:
            download_voice(config.PIPER_VOICE, model_dir)
        except Exception as e:
            raise RuntimeError(
                f"Couldn't get Piper voice '{config.PIPER_VOICE}'. Double check the id "
                f"matches exactly what's shown on https://rhasspy.github.io/piper-samples/. "
                f"Original error: {e}"
            ) from e

    print(f"[tts] loading Piper voice '{config.PIPER_VOICE}'...")
    # download_dir is where Chinese voices pull g2pW (pinyin) on first use
    _voice = PiperVoice.load(
        str(model_path),
        use_cuda=config.PIPER_USE_CUDA,
        download_dir=str(model_dir),
    )
    return _voice


def _synthesize_sync(text: str) -> bytes:
    voice = _load_voice()

    syn_config = SynthesisConfig(
        volume=config.PIPER_VOLUME,
        length_scale=config.PIPER_LENGTH_SCALE,
        noise_scale=config.PIPER_NOISE_SCALE,
        noise_w_scale=config.PIPER_NOISE_W_SCALE,
        normalize_audio=True,
    )

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file, syn_config=syn_config)

    return buffer.getvalue()


async def synthesize(text: str) -> bytes:
    """Returns WAV audio bytes for the given text. Piper's inference is
    CPU-bound and blocking, so it runs in a worker thread."""

    if not text or not text.strip():
        return b""

    return await asyncio.to_thread(_synthesize_sync, text)
