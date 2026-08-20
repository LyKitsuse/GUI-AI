# Voice (WIP — last priority)

This package is a stub. The original project referenced `voice/player.py`,
`voice/receiver.py`, `voice/stt.py`, `voice/live_stt.py`, and
`voice/decoder.py`, but their source wasn't part of what got shared for
this refactor, so they aren't reproduced here — guessing at their
contents would just be wrong.

To finish wiring voice back up:

1. Drop your existing `player.py`, `receiver.py`, `stt.py`, `live_stt.py`,
   and `decoder.py` into this folder.
2. Set `OPUS_DLL_PATH` in `.env` to your local opus DLL/shared library
   path — `try_load_opus()` in `setup.py` reads it instead of a hardcoded
   Windows path.
3. Re-add the `STTSink` class and the `/savevoice` command in `bot.py`,
   and start `stt_loop()` from `on_ready()`.

Everything else in the bot — chat, memory, search, reminders, documents —
works fully without this.
