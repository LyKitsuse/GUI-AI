# GUI AI

GUI AI is a personal AI assistant powered by a locally hosted Large Language Model (LLM) through LM Studio.

The project integrates with Discord to provide an interactive AI companion capable of answering questions, remembering users, searching the web, and processing image inputs.

The goal of GUI AI is to create a customizable AI assistant with a modular architecture that supports memory, tools, and future AI capabilities.

---

# Features

## AI Chat Assistant

- Powered by local LLMs through LM Studio
- Discord-based interaction
- Supports natural conversations
- Supports image inputs
- Customizable AI behavior through prompts

---

## Project Structure

```
gui-ai/
├── bot.py                 Discord entry point (thin — wires events to pipeline)
├── config.py               All models, endpoints, paths, tuning knobs
├── personality.txt
├── requirements.txt
├── .env.example
│
├── core/
│   ├── llm_client.py        Shared OpenAI-compatible client (LM Studio)
│   ├── chat.py                Llama chat + tool-calling loop (search/reminders/memory)
│   ├── vision.py              Qwen image understanding
│   └── context.py             Assembles memory + history + study doc into prompt context
│
├── memory/
│   ├── db.py                  Shared sqlite connection + schema
│   ├── short_term.py          Rolling recent-conversation window
│   ├── long_term.py           Durable per-user facts
│   ├── relevance.py           Keyword-overlap filter (memory ≠ every prompt)
│   ├── extractor.py           Dedicated LLM call for extracting long-term facts
│   ├── pipeline.py            Paces extraction (every N turns, background task)
│   ├── reminders.py
│   └── dm_manager.py           Optional DM allowlist (present, not wired by default)
│
├── tools/
│   └── search.py               web_search tool (DuckDuckGo via ddgs)
│
├── study/
│   ├── manager.py, loader.py, session.py    Document upload + reading (PDF/DOCX/PPTX/TXT/MD)
│
├── voice/                      Stub — see voice/README.md (last priority)
│
└── data/                        gui_ai.db lives here (gitignored)
```

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Fill in `DISCORD_TOKEN` and, once you know your LM Studio model IDs,
`CHAT_MODEL` / `VISION_MODEL`.

### 3. Set up LM Studio

1. Load a **Llama** instruct model (3.1+) for chat, and a **Qwen**
   vision model for image understanding.
2. Start the Local Server (`http://localhost:1234/v1` by default).
3. Note the exact model IDs shown in LM Studio and put them in `.env` as
   `CHAT_MODEL` and `VISION_MODEL`.

> **Tool calling note:** `core/chat.py` uses native OpenAI-style function
> calling for search/reminders/memory. Most current Llama-3.1+ instruct
> builds support this in LM Studio. If your loaded model doesn't, chat
> still works — it just won't reach for those tools until you switch
> models.

### 4. Run

```bash
python bot.py
```

---

## Usage

**DM the bot** — it replies to any direct message.

**Mention it in a server** — `@GUI AI explain python classes`.

**Slash commands:**
- `/ping` — health check
- `/summon` — join your voice channel (voice is WIP, see `voice/README.md`)

**Reminders, search, and memory** now all happen automatically through
tool calls — just talk normally:
- "remind me to submit my project at 18:00"
- "what's a reminder do I have pending?"
- "cancel that reminder"
- "remember that I'm a CS student" (or it'll pick this up passively too)
- "what's the weather like right now" → triggers `web_search`

---

## License

Personal learning / experimentation project.