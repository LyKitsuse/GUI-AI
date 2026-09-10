# config.py
#
# Every setting the bot needs, read once from the environment and
# exposed as plain module-level constants. Nothing else in the codebase
# should call os.getenv() directly — import from here instead.

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _get_int(name, default):
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _get_float(name, default):
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


# --- Discord ---
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "")
OWNER_ID = _get_int("OWNER_ID", 0)

# --- LM Studio ---
LM_STUDIO_BASE_URL = os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1")
LM_STUDIO_API_KEY = os.getenv("LM_STUDIO_API_KEY", "lm-studio")

# Dialogue and vision are separate models on purpose — a text model tends
# to hold personality/JSON-format instructions far more reliably than a
# vision model, so images get described by VISION_MODEL first and that
# description is handed to CHAT_MODEL as plain text.
CHAT_MODEL = os.getenv("CHAT_MODEL", "qwen/qwen3-vl-4b")
VISION_MODEL = os.getenv("VISION_MODEL", "qwen/qwen3-vl-4b")

# --- Memory ---
SHORT_TERM_LIMIT = _get_int("SHORT_TERM_LIMIT", 10)
MEMORY_EXTRACT_EVERY_N_TURNS = _get_int("MEMORY_EXTRACT_EVERY_N_TURNS", 6)
MAX_MEMORIES_INJECTED = _get_int("MAX_MEMORIES_INJECTED", 3)

CHAT_TEMPERATURE = _get_float("CHAT_TEMPERATURE", 0.8)
CHAT_MAX_TOKENS = _get_int("CHAT_MAX_TOKENS", 600)
CHAT_FREQUENCY_PENALTY = _get_float("CHAT_FREQUENCY_PENALTY", 0.4)
CHAT_PRESENCE_PENALTY = _get_float("CHAT_PRESENCE_PENALTY", 0.3)

# --- Voice (STT/TTS) ---
WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "small")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

VC_SILENCE_SECONDS = _get_float("VC_SILENCE_SECONDS", 1.2)
VC_MIN_SPEECH_MS = _get_int("VC_MIN_SPEECH_MS", 400)

# Piper (local/offline TTS). Voice id format: en_US-lessac-medium
# Browse and preview the full catalog: https://rhasspy.github.io/piper-samples/
PIPER_VOICE = os.getenv("PIPER_VOICE", "en_US-lessac-medium")
PIPER_LENGTH_SCALE = _get_float("PIPER_LENGTH_SCALE", 1.0)    # >1 slower, <1 faster
PIPER_NOISE_SCALE = _get_float("PIPER_NOISE_SCALE", 0.667)     # audio variation
PIPER_NOISE_W_SCALE = _get_float("PIPER_NOISE_W_SCALE", 0.8)    # speaking-rhythm variation
PIPER_VOLUME = _get_float("PIPER_VOLUME", 1.0)
PIPER_USE_CUDA = os.getenv("PIPER_USE_CUDA", "false").lower() == "true"

# --- Paths ---
BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / os.getenv("DATA_DIR", "data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

PIPER_MODEL_DIR = DATA_DIR / "piper_voices"
PIPER_MODEL_DIR.mkdir(parents=True, exist_ok=True)

TEMP_DIR = BASE_DIR / "temp"
TEMP_DIR.mkdir(parents=True, exist_ok=True)

MEMORIES_DB = str(DATA_DIR / "memories.db")
SHORT_TERM_DB = str(DATA_DIR / "short_term.db")
REMINDERS_DB = str(DATA_DIR / "reminders.db")
DM_USERS_FILE = str(DATA_DIR / "dm_users.json")

PERSONALITY_FILE = str(BASE_DIR / "personality.txt")
