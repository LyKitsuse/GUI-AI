import re
from datetime import datetime

import config

_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.S | re.I)
_NAME_PREFIX = re.compile(r"^\s*GUI(?:-sama)?\s*:\s*", re.I)


def clean_reply(text: str) -> str:
    """Strips reasoning tags and an echoed 'GUI:' prefix from model output."""
    text = _THINK_BLOCK.sub("", text or "")
    if "</think>" in text:
        text = text.split("</think>")[-1]
    if "<think>" in text:  # unclosed: the model ran out of tokens mid-thought
        text = text.split("<think>")[0]
    return _NAME_PREFIX.sub("", text.strip()).strip()


def trim_loops(text: str) -> tuple[str, bool]:
    """Stops at the first line that repeats an earlier line. Returns
    (text before the repeat, whether a loop was found)."""
    seen, kept = set(), []
    for line in text.splitlines():
        key = re.sub(r"\W+", " ", line.lower()).strip()
        if len(key) >= 4:
            if key in seen:
                return "\n".join(kept).strip(), True
            seen.add(key)
        kept.append(line)
    return text, False


def flatten_lines(text: str) -> str:
    """Joins the one-fragment-per-line style into normal flowing text.
    Blank lines (paragraphs) and fenced code blocks are left alone."""
    parts = re.split(r"(```.*?```)", text, flags=re.S)
    out = []
    for part in parts:
        if part.startswith("```"):
            out.append(part)
        else:
            out.append(re.sub(r"(?<!\n)\n(?!\n)\s*", " ", part))
    return "".join(out).strip()


def is_owner(user_id: int) -> bool:
    return bool(config.OWNER_ID) and user_id == config.OWNER_ID


def split_message(text: str, limit: int = 1900) -> list[str]:
    """Splits on newlines/spaces so long replies are sent, not truncated."""
    text = text.strip()
    chunks = []
    while len(text) > limit:
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = text.rfind(" ", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    if text:
        chunks.append(text)
    return chunks


def in_quiet_hours(now: datetime | None = None) -> bool:
    start, end = config.QUIET_HOURS_START, config.QUIET_HOURS_END
    if start == end:
        return False
    hour = (now or datetime.now()).hour
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end