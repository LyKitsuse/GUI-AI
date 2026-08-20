"""Builds the extra context handed to the chat model for a given turn.

Long-term memory is only included when it's actually relevant to what the
user just said -- not on every single message -- so the prompt doesn't
balloon and the bot doesn't randomly bring up unrelated stored facts.
"""
import config
from memory.short_term import get_short_term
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

    history = get_short_term(user_id)
    if history:
        convo = "\n".join(f"{role}: {msg}" for role, msg in history)
        parts.append(f"Recent conversation:\n{convo}")

    if study_context:
        parts.append(study_context)

    return "\n\n".join(parts)
