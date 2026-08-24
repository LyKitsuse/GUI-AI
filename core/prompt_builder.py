# core/prompt_builder.py
#
# Glue layer: combines awareness (core/context.py), long/short-term
# memory, and study-session context into the final prompt handed to
# ai.chat.ask_ai. Also owns saving each turn back into memory, and
# gates long-term memory extraction to every N turns so we're not
# spending an extra LLM call on every single message.

import config
from core.context import build_awareness
from memory.extractor import extract_memory
from memory.long_term import add_memory, get_memories
from memory.short_term import add_short_term, get_short_term


def build_memory_context(user_id: str) -> str:
    memories = get_memories(user_id)
    if not memories:
        return ""

    return "You remember these things about the user:\n\n" + "\n".join(
        f"- {m}" for m in memories
    )


def build_history_context(user_id: str) -> str:
    short_term = get_short_term(user_id)
    if not short_term:
        return ""

    lines = ["Recent Conversation:"]
    for role, text in short_term:
        lines.append(f"\n{role}:\n{text}")

    return "\n".join(lines)


def create_prompt(user_id: str, message, clean_text: str, study_manager, image_description: str = "") -> str:
    """Prompt for a normal text message (DM or @mention)."""

    awareness = build_awareness(message)
    long_term = build_memory_context(user_id)
    conversation = build_history_context(user_id)

    study_context = ""
    if study_manager.has_session(user_id):
        study_context = study_manager.get_context(user_id)

    image_block = f"\n[Attached Image]\n{image_description}\n" if image_description else ""

    return f"""
{awareness}

{long_term}
{conversation}
{study_context}
{image_block}
Current User Message:
{clean_text}
"""


def create_voice_prompt(user_id: str, vc_awareness: str, spoken_text: str) -> str:
    """Prompt for a live voice-chat utterance. No discord.Message exists
    here, so awareness comes in as a plain string from
    core.context.build_vc_awareness instead."""

    long_term = build_memory_context(user_id)
    conversation = build_history_context(user_id)

    return f"""
{vc_awareness}
This message came in through live voice chat — the user is speaking,
not typing. Keep the reply short and conversational, like you're
actually talking on a call.

{long_term}
{conversation}

They just said:
{spoken_text}
"""


def save_chat_history(user_id: str, user_message: str, ai_reply: str, turn_count: int):
    add_short_term(user_id, "user", user_message)
    add_short_term(user_id, "assistant", ai_reply)

    if turn_count % config.MEMORY_EXTRACT_EVERY_N_TURNS != 0:
        return

    conversation = f"User:\n{user_message}\n\nAssistant:\n{ai_reply}"
    memories = extract_memory(conversation)

    for memory in memories:
        try:
            add_memory(
                user_id,
                memory["type"],
                memory["memory"],
                memory.get("importance", 5),
            )
        except (KeyError, TypeError):
            continue
