"""Central configuration for GUI AI.

Every model name, endpoint, path, and tunable knob lives here instead of
being hardcoded across the codebase (as it was before this refactor).
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# --- Discord -----------------------------------------------------------------
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

# --- LM Studio / models --------------------------------------------------------
LM_STUDIO_BASE_URL = os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1")
LM_STUDIO_API_KEY = os.getenv("LM_STUDIO_API_KEY", "lm-studio")

# Chat/reasoning uses a Llama model. Image understanding uses Qwen's vision
# model. Load both in LM Studio and point these at their exact model IDs
# (as shown in LM Studio's "Local Server" tab / `lms ls`).
CHAT_MODEL = os.getenv("CHAT_MODEL", "llama-3.1-8b-instruct")
VISION_MODEL = os.getenv("VISION_MODEL", "qwen/qwen3-vl-8b")

# --- Storage -------------------------------------------------------------------
# Everything lives in one sqlite file under data/ instead of three
# inconsistently-pathed .db files scattered around the repo root.
DB_PATH = str(DATA_DIR / "gui_ai.db")
PERSONALITY_PATH = BASE_DIR / "personality.txt"

# --- Memory tuning ----------------------------------------------------------------
SHORT_TERM_LIMIT = int(os.getenv("SHORT_TERM_LIMIT", "10"))

# Long-term memory extraction runs every N short-term turns instead of
# after every single message -- keeps memory "consistent" (it still
# happens regularly) without an extra LLM call on every reply.
MEMORY_EXTRACT_EVERY_N_TURNS = int(os.getenv("MEMORY_EXTRACT_EVERY_N_TURNS", "6"))

# How many long-term memories can be injected into a single prompt, and
# only when they're actually relevant to what's being said (see
# memory/relevance.py) -- not dumped in on every message.
MAX_MEMORIES_INJECTED = int(os.getenv("MAX_MEMORIES_INJECTED", "3"))

# --- Random, unprompted DMs (/dmme opt-in) ----------------------------------------
# She's only online ~2 hours/day, so this defaults tighter than you'd
# normally want -- a wide interval would mean most sessions never fire one
# at all. Picks a random wait between these two, per DM sent.
RANDOM_DM_MIN_MINUTES = float(os.getenv("RANDOM_DM_MIN_MINUTES", "15"))
RANDOM_DM_MAX_MINUTES = float(os.getenv("RANDOM_DM_MAX_MINUTES", "30"))

# --- Random DMs ---------------------------------------------------------------
# GUI can only run ~2 hours a day, so these default tighter than they
# otherwise might -- a random interval between MIN and MAX minutes,
# picking one opted-in user (via /dmme) each time. Over a 2 hour session
# that's roughly 3-6 unprompted DMs across everyone who's opted in.
RANDOM_DM_MIN_MINUTES = float(os.getenv("RANDOM_DM_MIN_MINUTES", "15"))
RANDOM_DM_MAX_MINUTES = float(os.getenv("RANDOM_DM_MAX_MINUTES", "30"))

# --- Voice (last priority / optional) --------------------------------------------
# Leave blank to disable voice entirely. No more hardcoded Windows paths.
OPUS_DLL_PATH = os.getenv("OPUS_DLL_PATH", "")
