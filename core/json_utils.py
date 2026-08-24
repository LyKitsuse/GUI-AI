# core/json_utils.py
#
# LM Studio models don't always return clean JSON — they sometimes wrap
# it in markdown fences, or emit an unescaped literal newline inside a
# string value. This centralizes the cleanup logic that used to be
# duplicated across ai.py, bot.py, and extractor.py.

import json
import re


def strip_code_fences(text: str) -> str:
    text = text.strip()

    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text, count=1).strip()
        if text.endswith("```"):
            text = text[: -len("```")].strip()
        else:
            text = text.replace("```", "").strip()

    return text


def escape_newlines_in_strings(text: str) -> str:
    """Turns literal newlines that fall inside a JSON string value into
    the escaped \\n sequence, without touching newlines that are just
    formatting whitespace between tokens."""

    fixed = []
    inside_string = False
    escaped = False

    for char in text:
        if char == '"' and not escaped:
            inside_string = not inside_string

        if char == "\n" and inside_string:
            fixed.append("\\n")
        else:
            fixed.append(char)

        escaped = (char == "\\" and not escaped)

    return "".join(fixed)


def safe_json_loads(raw: str, default=None):
    """Best-effort JSON parsing for LLM output. Tries a straight parse
    first, then retries after stripping markdown fences and escaping
    stray newlines. Returns `default` if nothing works — never raises."""

    if not raw:
        return default

    cleaned = strip_code_fences(raw)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    fixed = escape_newlines_in_strings(cleaned)

    try:
        return json.loads(fixed)
    except json.JSONDecodeError:
        return default
