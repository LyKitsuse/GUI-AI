"""Builds the extra context handed to the chat model for a given turn.

Short-term (raw recent-conversation) injection was removed on purpose:
dropping GUI's own prior reply back into the prompt as flat text caused
local-model repetition loops -- she'd anchor on whatever line was sitting
in the context and echo it turn after turn, regardless of what was
actually being said to her. Each message is now handled fresh.

Long-term memory is still included, but only when relevant to the
current message (see memory/relevance.py) -- not on every turn.
"""
import config
from memory.long_term import get_all_memories
from memory.relevance import select_relevant


def build_context(user_id: str, message: str, study_context: str = "") -> str:
    parts = []

    memories = get_all_memories(user_id)
    relevant = select_relevant(message, memories, max_items=config.MAX_MEMORIES_INJECTED)
    if relevant:
        parts.append(
            "Relevant things you remember about this user:\n"
            + "\n".join(f"- {m}" for m in relevant)
        )

    if study_context:
        parts.append(study_context)

    return "\n\n".join(parts)
