# memory/extractor.py
#
# NOTE on a bug fixed here: the old extractor called ask_ai(prompt) —
# the function that wraps every reply in a {"reply": ..., "reminder":
# ..., "search": ...} envelope — and then tried to json.loads() the
# result expecting a plain array of memories. That parse would either
# fail outright, or "succeed" and hand back the wrong shape entirely.
# This uses ai.chat.ask_ai_plain instead, which returns a bare
# completion with no envelope, so the array comes back as written.

from ai.chat import ask_ai_plain
from core.json_utils import safe_json_loads

EXTRACTION_PROMPT = """
Extract important long-term memories from this conversation.

Only remember:
- Preferences
- Personal facts
- Important events

Do not remember:
- Greetings
- Questions
- Temporary things

Return ONLY a JSON array, nothing else. Format:

[
  {{"type": "profile", "memory": "User likes Minecraft", "importance": 8}}
]

If nothing is worth remembering, return [].

Conversation:
{conversation}
"""


def extract_memory(conversation: str) -> list:
    prompt = EXTRACTION_PROMPT.format(conversation=conversation)
    raw = ask_ai_plain(prompt)
    result = safe_json_loads(raw, default=[])
    return result if isinstance(result, list) else []
