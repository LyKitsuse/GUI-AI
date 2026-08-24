# ai/chat.py
#
# All dialogue goes through CHAT_MODEL. Image content never reaches this
# model directly — see ai/vision.py, which describes images with
# VISION_MODEL first, and that description gets folded into the text
# prompt sent here.

from datetime import datetime

import config
from ai.client import client
from core.json_utils import safe_json_loads
from core.text_utils import trim_repetition

with open(config.PERSONALITY_FILE, "r", encoding="utf-8") as f:
    PERSONALITY = f.read()

RESPONSE_FORMAT_INSTRUCTIONS = """
You must analyze the user's request and return ONLY valid JSON.

Do not use markdown.
Do not add explanations outside the JSON.

Format:

{
    "reply": "your normal response to the user",

    "reminder": {
        "create": false,
        "time": "",
        "message": ""
    },

    "search": {
        "needed": false,
        "query": ""
    }
}

Rules:

Reminder:
- Set reminder.create to true only when the user explicitly asks to be reminded in the future.
- Extract the reminder time and message.
- Do not treat "search for", "look up", "find", or "give me information about" as reminders.
- Anything related to nsfw, porn, etc., if you suspect anything related to those, reply with "Filtered" and not with anything else.

Search:
- Set search.needed to true when the user needs current or changing information.
- Examples:
  - latest news
  - current events
  - weather
  - prices
  - sports results
  - information that may have changed recently

- Set search.needed to false for:
  - casual conversation
  - general knowledge
  - opinions
  - creative writing

IMPORTANT:
The reply field must escape all newlines.
Use \\n instead of actual line breaks.
The entire response must be valid JSON parseable by Python json.loads().

Always keep the reply in GUI-sama's personality.
"""

DEFAULT_RESULT = {
    "reply": "...my brain just glitched. Say that again?",
    "reminder": {"create": False, "time": "", "message": ""},
    "search": {"needed": False, "query": ""},
}


def _system_prompt() -> str:
    now = datetime.now()
    return f"""{PERSONALITY}

Current Date: {now.strftime('%A, %B %d, %Y')}
Current Time: {now.strftime('%I:%M %p')}

{RESPONSE_FORMAT_INSTRUCTIONS}
"""


def ask_ai(text: str, web_results: str = "") -> dict:
    """Sends one dialogue turn to CHAT_MODEL. Always returns a dict with
    'reply', 'reminder', and 'search' keys — never raises on malformed
    JSON, falls back to DEFAULT_RESULT instead."""

    prompt = text

    if web_results:
        prompt += f"""

The following information was retrieved from a web search.

Use it only if it is relevant and helpful.

Web Search Results:
{web_results}
"""

    messages = [
        {"role": "system", "content": _system_prompt()},
        {"role": "user", "content": prompt},
    ]

    response = client.chat.completions.create(
        model=config.CHAT_MODEL,
        messages=messages,
        temperature=config.CHAT_TEMPERATURE,
        max_tokens=config.CHAT_MAX_TOKENS,
        frequency_penalty=config.CHAT_FREQUENCY_PENALTY,
        presence_penalty=config.CHAT_PRESENCE_PENALTY,
    )

    raw = response.choices[0].message.content.strip()
    print("[CHAT RAW]", raw)

    result = safe_json_loads(raw, default=None)

    if not isinstance(result, dict):
        result = dict(DEFAULT_RESULT)
        result["reply"] = raw or DEFAULT_RESULT["reply"]

    result.setdefault("reply", DEFAULT_RESULT["reply"])
    result.setdefault("reminder", dict(DEFAULT_RESULT["reminder"]))
    result.setdefault("search", dict(DEFAULT_RESULT["search"]))

    result["reply"] = trim_repetition(result["reply"])

    return result


def ask_ai_plain(prompt: str) -> str:
    """Plain completion with no personality wrapper and no JSON envelope.
    Used by things like the memory extractor that just need raw text
    back, not a reply/reminder/search structure."""

    response = client.chat.completions.create(
        model=config.CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )

    return response.choices[0].message.content.strip()
