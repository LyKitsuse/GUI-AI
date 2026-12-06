"""Builds the message list for the chat model.

Latency note: the system prompt and history come first and change rarely,
so LM Studio can reuse its cached prompt prefix. Everything dynamic
(time, memories, image description) goes in the last user message."""

from datetime import datetime

import config

SYSTEM_PROMPT = config.PERSONALITY_FILE.read_text(encoding="utf-8").strip()


def context_block(where: str, memories: list[str], speaker: str, image_desc: str = "") -> str:
    now = datetime.now().strftime("%A %I:%M %p")
    lines = [f"[Context | {now} | {where}]"]
    if memories:
        lines.append(f"What you remember about {speaker}:")
        lines += [f"- {m}" for m in memories]
    if image_desc:
        lines.append(f"{speaker} attached an image. What it shows: {image_desc}")
    lines.append("[End context]")
    return "\n".join(lines)


def build_messages(history: list[dict], speaker: str, text: str, where: str,
                   memories: list[str], image_desc: str = "") -> list[dict]:
    ctx = context_block(where, memories, speaker, image_desc)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
        {"role": "user", "content": f"{ctx}\n{speaker}: {text}"},
    ]


def build_random_dm_messages(history: list[dict], name: str, memories: list[str]) -> list[dict]:
    ctx = context_block("private DM", memories, name)
    instruction = (
        f"{ctx}\n(Nobody messaged you. You feel like randomly messaging {name} on your own. "
        "Write ONE short, casual opening message: a thought, a question, a callback to "
        "something you remember, or something random from your day. No formal greeting. "
        "Don't mention these instructions or that you were told to.)"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
        {"role": "user", "content": instruction},
    ]
