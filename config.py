"""All settings, read once from .env. Nothing else calls os.getenv()."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


def _int(name, default):
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _float(name, default):
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


# Discord
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "")
OWNER_ID = _int("OWNER_ID", 0)

# LM Studio
LM_STUDIO_BASE_URL = os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1")
LM_STUDIO_API_KEY = os.getenv("LM_STUDIO_API_KEY", "lm-studio")
CHAT_MODEL = os.getenv("CHAT_MODEL", "qwen/qwen3-4b-instruct-2507")
VISION_MODEL = os.getenv("VISION_MODEL", "qwen/qwen3-vl-4b")
LLM_TIMEOUT = _float("LLM_TIMEOUT", 90)

# Replies
CHAT_TEMPERATURE = _float("CHAT_TEMPERATURE", 0.8)
CHAT_MAX_TOKENS = _int("CHAT_MAX_TOKENS", 250)
CHAT_FREQUENCY_PENALTY = _float("CHAT_FREQUENCY_PENALTY", 0.3)
HISTORY_MESSAGES = _int("HISTORY_MESSAGES", 8)

# Long-term memory
MEMORY_RECALL_LIMIT = _int("MEMORY_RECALL_LIMIT", 5)
MEMORY_EXTRACT_EVERY_N_TURNS = _int("MEMORY_EXTRACT_EVERY_N_TURNS", 4)
MEMORY_MAX_PER_USER = _int("MEMORY_MAX_PER_USER", 150)

# Images
IMAGE_MAX_SIDE = _int("IMAGE_MAX_SIDE", 768)
IMAGE_MAX_BYTES = 10 * 1024 * 1024

# Random DMs
RANDOM_DM_ENABLED = _bool("RANDOM_DM_ENABLED", True)
RANDOM_DM_CHECK_MINUTES = max(1, _int("RANDOM_DM_CHECK_MINUTES", 20))
RANDOM_DM_CHANCE = _float("RANDOM_DM_CHANCE", 0.25)
RANDOM_DM_MIN_HOURS = _float("RANDOM_DM_MIN_HOURS", 8)
QUIET_HOURS_START = _int("QUIET_HOURS_START", 23)
QUIET_HOURS_END = _int("QUIET_HOURS_END", 9)

# Voice (future)
VOICE_ENABLED = _bool("VOICE_ENABLED", False)

# Paths
DATA_DIR = BASE_DIR / os.getenv("DATA_DIR", "data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = str(DATA_DIR / "gui.db")
PERSONALITY_FILE = BASE_DIR / "personality.txt"
