"""Paces long-term memory extraction so it doesn't run on every turn.

Call maybe_extract_memory() from the Discord event-loop thread (i.e. from
an `async def` handler, not from inside asyncio.to_thread) since it uses
asyncio.create_task under the hood.
"""
import asyncio

import config
from memory.short_term import get_short_term, count_since_last_extraction, trim_short_term
from memory.long_term import add_memory
from memory.extractor import extract_memories


def maybe_extract_memory(user_id: str):
    """Fire off a background extraction pass every N turns.

    Decoupled from the reply path on purpose: the user gets their answer
    immediately, and the extra LLM call for memory extraction happens
    after, without adding latency to the reply itself.
    """
    turns = count_since_last_extraction(user_id)

    if turns == 0 or turns % config.MEMORY_EXTRACT_EVERY_N_TURNS != 0:
        return

    asyncio.create_task(_extract_and_store(user_id))


async def _extract_and_store(user_id: str):
    history = get_short_term(user_id, limit=config.MEMORY_EXTRACT_EVERY_N_TURNS * 2)
    if not history:
        return

    conversation_text = "\n".join(f"{role}: {msg}" for role, msg in history)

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

    trim_short_term(user_id)
