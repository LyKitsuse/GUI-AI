# GUI

A lightweight Discord companion with a distinct personality, long-term memory
and image reading, running entirely on local models through **LM Studio**.
Built on **py-cord**.

## What she does

| Feature | How |
|---|---|
| Replies | @mention her (or reply to her) in a server; DM her if you're the owner or on the DM list |
| Random DMs | Owner picks people with `/dm add`; she occasionally messages them first, using what she remembers about them |
| Personality | `personality.txt`, edit it freely, restart to apply |
| Long-term memory | Facts about each user, recalled by relevance, written in the background |
| Images | Attached image goes to `VISION_MODEL`; the description is handed to `CHAT_MODEL` |
| Voice (future) | `/join` and `/leave` scaffold plus TTS/STT hooks, off by default |

## Why it's faster than before

The old bot was slow for structural reasons, not model reasons:

1. **One plain-text LLM call per reply.** The old flow forced a JSON envelope
   (reply/reminder/search), which small models handle badly, and often needed a
   second call for search. Removed.
2. **Nothing heavy on the reply path.** Short-term history lives in RAM. Memory
   recall is keyword matching in SQLite (milliseconds), with no embedding model.
3. **Memory writing is background work.** Extraction runs every few turns and
   *waits until no reply is in flight*, so it never competes with you for the GPU.
4. **Prompt-cache friendly.** The system prompt and history come first and rarely
   change; time, memories and image text go in the final message. LM Studio can
   reuse the cached prefix.
5. **Small prompt, small output.** Condensed personality, `CHAT_MAX_TOKENS=250`,
   8-message history, 5 recalled memories max.
6. **Images are downscaled** (768px JPEG) before the vision model sees them.
7. **Lean Discord setup.** No members intent, no voice libraries unless enabled.
8. **Nothing loads until needed.** No Whisper/Piper at startup; the vision model
   is only called when an image is attached.

### LM Studio tips
- Set `CHAT_MODEL` and `VISION_MODEL` to the **same model** if it's vision-capable
  (e.g. `qwen/qwen3-vl-4b`): one model stays loaded, no swapping. Use two different
  models only if you want a stronger chat model; then make sure both fit in memory,
  or the first image after a chat will pay a model-swap delay.
- Use an *instruct* (non-thinking) model for chat. If a model emits `<think>`
  blocks, they are stripped, but they still cost time.
- Keep context length modest (4096 is plenty) and disable model auto-unload/TTL.

## What changed from the old project

**Kept and reworked:** Discord bot, DMs (now an owner-managed list instead of a
check that was never enforced), personality, long-term memory, image reading
(separate vision model), LM Studio.

**Removed** (not in the new scope): study/document uploads, web search, reminders,
the JSON reply envelope, the "Filtered" keyword hack (NSFW handling is now an
in-character line in the personality), Piper/Whisper/edge-tts voice code, and the
per-message SQLite short-term store.

**Fixed along the way:** images were always labeled `image/png` regardless of type;
long replies are now split instead of truncated; memory extraction no longer
duplicates facts.

## Setup

1. Python 3.10+.
2. `pip install -r requirements.txt`
   (don't also install `discord.py`; it conflicts with py-cord)
3. `cp .env.example .env` and set `DISCORD_TOKEN`, `OWNER_ID`, `CHAT_MODEL`, `VISION_MODEL`.
4. In LM Studio load your model(s) and start the local server.
5. Discord Developer Portal: enable **Message Content Intent** only.
   Invite with the `bot` and `applications.commands` scopes.
6. `python bot.py`

## Commands

| Command | Who | |
|---|---|---|
| `/ping` | anyone | latency |
| `/memories` | anyone | see what she remembers about you (private) |
| `/forget` | anyone | wipe your memories |
| `/optout`, `/optin` | anyone | stop/allow random DMs to you |
| `/dm add <user> [random_dms]` | owner | allow DMs and (optionally) random DMs |
| `/dm remove <user>` | owner | remove from list |
| `/dm list` | owner | show list |
| `/dm now <user>` | owner | trigger a random DM now (testing) |

## Memory behavior

- Every `MEMORY_EXTRACT_EVERY_N_TURNS` (default 4) exchanges with a user, one
  background call extracts new lasting facts as short sentences.
- The extractor is shown what's already known; near-duplicates are merged and
  their importance goes up, so repeated facts get stronger instead of piling up.
- Each user is capped at `MEMORY_MAX_PER_USER`; the weakest/oldest are pruned.
- Recall = facts overlapping the current message + up to 2 top "core" facts.
- Limitation: a buffered batch is lost if the bot stops before it's extracted,
  and contradictions are not auto-resolved (use `/forget` or a future per-fact delete).

## Random DM behavior

Every `RANDOM_DM_CHECK_MINUTES`, outside quiet hours, each eligible target
(cooldown `RANDOM_DM_MIN_HOURS`) gets a `RANDOM_DM_CHANCE` roll; at most one DM per
check. Targets who close DMs are auto-disabled. Quiet hours use the bot machine's local time.

## Voice roadmap

Set `VOICE_ENABLED=true` and `pip install -r requirements-voice.txt` to get `/join`
and `/leave`. Next steps:

1. **TTS:** implement `voice.base.TTS` (Piper) and set `self.tts` in `cogs/voice.py`.
   The `gui_reply` event already fires after every server reply.
2. **STT:** implement `voice.base.STT` (faster-whisper), call it at `/join`, and in
   `_on_utterance` reuse the `Chat._respond` pipeline. Keep both engines lazy-loaded
   so they cost nothing until voice is used.
   Heads-up: py-cord voice *receive* was broken by Discord's DAVE encryption when
   this was written (Pycord-Development/pycord#3139); check its status first.

## Layout

```
bot.py            entry point, wires services
config.py         all settings (.env)
personality.txt   her character
core/             llm, memory, history, prompt, images, db, dm_targets, util
cogs/             chat, commands, random_dm, voice (future)
voice/            TTS/STT interfaces (future)
```
