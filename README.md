# GUI AI

GUI AI is a personal Discord companion powered by a locally hosted LLM
through LM Studio, built on **pycord (py-cord)**.

---

# Features

- **Dialogue** — natural chat via a local LM Studio model, in DMs or by
  @mentioning the bot in a server.
- **Awareness** — the bot knows the server name, the channel it's in,
  and who's in the voice channel with the speaker, and folds that into
  every prompt.
- **Memory** — short-term (recent turns) and long-term (facts,
  preferences) memory per user, stored in SQLite.
- **Study feature** — upload a PDF, DOCX, PPTX, TXT, or MD file and ask
  questions about it.
- **Image reading** — attach an image and the bot will look at it.
- **Separate AI models** — dialogue and image-analysis use different
  model slots (`CHAT_MODEL` / `VISION_MODEL`), since vision models
  don't always follow personality/JSON instructions as reliably as
  text models.
- **Live voice chat** — `/summon` joins your VC, transcribes what you
  say with local Whisper (faster-whisper), replies in the channel, and
  speaks the reply back with TTS (edge-tts).

---

# Project Structure

```
gui-ai/
├── bot.py                 Main pycord bot: events + slash commands
├── config.py               All settings, loaded once from .env
├── personality.txt          GUI-sama's character sheet
│
├── ai/
│   ├── client.py             OpenAI client pointed at LM Studio
│   ├── chat.py                Dialogue model (CHAT_MODEL)
│   └── vision.py               Image analysis model (VISION_MODEL)
│
├── core/
│   ├── json_utils.py           Robust JSON parsing for LLM output
│   ├── context.py               Server/channel/VC awareness
│   └── prompt_builder.py         Combines awareness + memory + study context
│
├── memory/
│   ├── long_term.py             Long-term facts (SQLite)
│   ├── short_term.py             Recent conversation (SQLite)
│   ├── reminders.py               Reminders (SQLite)
│   ├── extractor.py                Pulls long-term memories out of a turn
│   └── dm_manager.py                DM allowlist
│
├── study/
│   ├── loader.py                 pdf/docx/pptx/txt/md → text
│   ├── session.py                  Per-user uploaded document(s)
│   └── manager.py                   Handles uploads + document context
│
├── tools/
│   └── search.py                  Web search (DuckDuckGo)
│
└── voice/
    ├── opus_loader.py             Portable libopus loading
    ├── stt.py                      Local speech-to-text (faster-whisper)
    ├── tts.py                       Text-to-speech (edge-tts)
    ├── player.py                     Plays TTS audio into a VC
    └── live_stt.py                    Live listen → transcribe → respond loop
```

---

# What changed from the old codebase

- **discord.py → pycord.** Slash commands are now `@bot.slash_command()`
  on a `discord.Bot`, no manual `CommandTree`/`tree.sync()`. Voice
  receiving uses pycord's built-in `discord.sinks`, so the external
  `discord-ext-voice-recv` dependency and the manual `OpusDecoder` are
  gone.
- **Opus loading is portable.** The old hardcoded
  `discord.opus.load_opus(r"C:\opus\libopus.dll")` only worked on one
  Windows machine. `voice/opus_loader.py` now searches normally and
  falls back per-platform.
- **Memory extraction bug fixed.** The old `extractor.py` called the
  reply/reminder/search-wrapped `ask_ai()` and tried to parse the
  result as a plain array of memories — it never actually extracted
  memories correctly. It now uses a plain completion instead.
- **Database layout consolidated.** The old code split short-term
  memory into a root-level `memory.db` while long-term memory lived in
  `memory/memories.db` — confusingly similar names, different folders.
  Everything now lives under `data/` with clear names
  (`memories.db`, `short_term.db`, `reminders.db`).
- **`MEMORY_EXTRACT_EVERY_N_TURNS` is now actually used** to gate how
  often memory extraction runs, instead of running (and burning an LLM
  call) on every single message.
- **DM allowlist is now enforced.** `DMManager` existed before but
  `on_message` never checked it. Now the owner always gets through;
  everyone else needs `/dmaccess`.
- **`/search` actually works**, `/forget`, `/reminders`, and
  `/cancelreminder` are new.
- Removed dead/duplicate files that weren't wired to anything:
  `reminder_extractor.py`, `conversation.py`, and the unused
  `should_search()` helper (search-need is decided inline by the main
  dialogue call).
- Long replies are now truncated to Discord's 2000-character limit
  instead of crashing the send.

---

# Setup

## 1. Install system dependencies

- **Python 3.10+**
- **ffmpeg** — required for TTS playback (`discord.FFmpegPCMAudio`).
  Install via your package manager and make sure it's on PATH.
- **libopus** — required for voice. On Debian/Ubuntu:
  `sudo apt install libopus0`. On Windows/macOS this is normally
  bundled with PyNaCl; `voice/opus_loader.py` will warn if it can't
  find it.

## 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

## 3. Configure environment variables

Copy `.env.example` to `.env` and fill it in:

```bash
cp .env.example .env
```

```dotenv
DISCORD_TOKEN=your_bot_token
OWNER_ID=your_discord_user_id

LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_API_KEY=lm-studio

CHAT_MODEL=qwen/qwen3-vl-4b
VISION_MODEL=qwen/qwen3-vl-4b
```

> **Never commit `.env`.** It's already in `.gitignore`.

## 4. LM Studio

Load a chat-capable model and a vision-capable model (they can be the
same model), start the local server (Local Server tab → Start), and
set `CHAT_MODEL` / `VISION_MODEL` in `.env` to whatever model IDs LM
Studio shows.

## 5. Discord Developer Portal

Enable, under your bot's settings:

- **Message Content Intent**
- **Server Members Intent** (needed for VC-occupant awareness)

Invite it with the `bot` and `applications.commands` scopes.

## 6. Run it

```bash
python bot.py
```

The first `/summon` will download the faster-whisper model
(`WHISPER_MODEL_SIZE`) if it isn't cached yet — that needs internet
once, then it runs fully offline.

---

# Commands

| Command | Description |
|---|---|
| `/ping` | Checks if the bot is online |
| `/summon` | Joins your voice channel and starts listening |
| `/leave` | Leaves voice |
| `/search <query>` | Searches the web and summarizes an answer |
| `/forget` | Wipes what GUI remembers about you |
| `/reminders` | Lists your pending reminders |
| `/cancelreminder <id>` | Cancels one of your reminders |
| `/dmaccess <user> <allow>` | Owner-only: grant/revoke DM access |

You can also just talk to GUI normally — DM her, or @mention her in a
server channel. Attach a PDF/DOCX/PPTX/TXT/MD to start a study session,
or attach an image to have her look at it.

---

# Notes on the voice module

`voice/live_stt.py` does its own silence-based turn segmentation on top
of pycord's raw per-packet audio callback, rather than using pycord's
usual "record everything, get one file at the end" flow — this is the
newest and least battle-tested part of the codebase. If turns feel
cut off early or dragged out, tune `VC_SILENCE_SECONDS` and
`VC_MIN_SPEECH_MS` in `.env`. If transcription comes out garbled,
double check that your installed pycord version still hands `Sink.write()`
16-bit PCM at 48kHz stereo (that's documented as the default, but worth
confirming against whatever version you install).

---

# License

Personal learning / experimentation project.
