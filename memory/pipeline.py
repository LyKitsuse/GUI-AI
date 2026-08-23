"""Paces long-term memory extraction so it doesn't run on every turn.

No longer reads from stored conversation history (short_term memory was
removed -- see core/context.py for why). Instead this extracts directly
from each fresh user/assistant exchange as it happens, and uses an
in-memory per-user counter to decide when to actually fire the extra LLM
call. The counter resets if the bot restarts, which is fine given GUI
typically runs in short online sessions rather than staying up 24/7.

Trade-off worth knowing: because there's no stored window anymore,
extraction only ever sees the single exchange it fires on, not the N
turns in between. The explicit `remember` tool in core/chat.py covers
anything the user wants guaranteed to stick regardless of this pacing.
"""
import asyncio
from collections import defaultdict

import config
from memory.long_term import add_memory
from memory.extractor import extract_memories

_turn_counts = defaultdict(int)


def maybe_extract_memory(user_id: str, user_message: str, assistant_reply: str):
    """Call from the Discord event-loop thread (an `async def` handler),
    not from inside asyncio.to_thread -- this uses asyncio.create_task.
    """
    _turn_counts[user_id] += 1

    if _turn_counts[user_id] % config.MEMORY_EXTRACT_EVERY_N_TURNS != 0:
        return

    asyncio.create_task(_extract_and_store(user_id, user_message, assistant_reply))


async def _extract_and_store(user_id: str, user_message: str, assistant_reply: str):
    conversation_text = f"user: {user_message}\nassistant: {assistant_reply}"

    memories = await asyncio.to_thread(extract_memories, conversation_text)

    for memory in memories:
        try:
            add_memory(
                user_id,
                memory.get("type", "profile"),
                memory["memory"],
                memory.get("importance", 5),
            )
        except (KeyError, TypeError):
            continue
