# Paste this in place of the existing "--- Voice (last priority / optional) ---"
# block at the bottom of config.py.

# --- Voice ---------------------------------------------------------------------
# Leave OPUS_DLL_PATH blank to disable voice entirely. No more hardcoded
# Windows paths.
OPUS_DLL_PATH = os.getenv("OPUS_DLL_PATH", "")

# faster-whisper model for STT. "tiny"/"base" are fine on CPU; "small"/
# "medium" want a GPU (set STT_DEVICE=cuda) if you want them to feel snappy.
STT_MODEL_SIZE = os.getenv("STT_MODEL_SIZE", "base")
STT_DEVICE = os.getenv("STT_DEVICE", "cpu")
STT_COMPUTE_TYPE = os.getenv("STT_COMPUTE_TYPE", "int8")

# How long someone has to stop talking before their audio gets flushed
# and transcribed.
STT_SILENCE_SECONDS = float(os.getenv("STT_SILENCE_SECONDS", "1.0"))

# edge-tts voice for spoken replies. Run `edge-tts --list-voices` to browse.
TTS_VOICE = os.getenv("TTS_VOICE", "en-US-JennyNeural")

VOICE_RECORDINGS_DIR = DATA_DIR / "recordings"
VOICE_RECORDINGS_DIR.mkdir(exist_ok=True)
