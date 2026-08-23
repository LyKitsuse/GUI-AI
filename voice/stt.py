"""
Speech-to-text using a local faster-whisper model.

Settings come from config.py (STT_MODEL_SIZE / STT_DEVICE /
STT_COMPUTE_TYPE) rather than being hardcoded here, matching the rest of
the project's "every tunable knob lives in config.py" convention. The
model is loaded once and cached -- loading it is the slow part.
"""
from faster_whisper import WhisperModel

import config

_model = None


def _get_model():
    global _model

    if _model is None:
        print(
            f"Loading faster-whisper model '{config.STT_MODEL_SIZE}' "
            f"on {config.STT_DEVICE}..."
        )
        _model = WhisperModel(
            config.STT_MODEL_SIZE,
            device=config.STT_DEVICE,
            compute_type=config.STT_COMPUTE_TYPE,
        )
        print("Whisper model loaded.")

    return _model


def transcribe_audio(path) -> str:
    """Transcribe a WAV file to text. Returns '' if nothing intelligible was said."""
    model = _get_model()

    segments, _info = model.transcribe(
        str(path),
        language="en",
        vad_filter=True,  # drops silent / non-speech chunks
        beam_size=5,
    )

    text = " ".join(segment.text.strip() for segment in segments)

    return text.strip()
