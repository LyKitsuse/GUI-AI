"""Long-term memory extraction.

Important fix vs. the original: the old extractor.py called ask_ai(),
which wraps every request in GUI-sama's persona and forces a completely
different JSON contract (reply/reminder/search). Asking that same
pipeline to also return a plain memory-list JSON array meant the model
was juggling two contradictory instructions in one call, which is
exactly the kind of thing that makes JSON parsing fail. This module talks
to the LLM directly with one small, focused prompt instead.

Pacing (how often this runs) lives in memory/pipeline.py, not here.
"""
import json

import config
from core.llm_client import client


EXTRACTION_PROMPT = """You extract durable long-term facts from a short conversation snippet.

Only extract:
- Stated preferences
- Personal facts (job, school, location, etc.)
- Important ongoing events or projects

Do not extract:
- Greetings, small talk, questions
- Anything temporary or already obvious from context

Return ONLY a JSON array, no markdown, no commentary. Example:
[{{"type": "profile", "memory": "User is studying Computer Science", "importance": 7}}]

If nothing is worth remembering, return [].

Conversation:
{conversation}
"""


def extract_memories(conversation_text: str):
    prompt = EXTRACTION_PROMPT.format(conversation=conversation_text)

    response = client.chat.completions.create(
        model=config.CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )

    raw = (response.choices[0].message.content or "").strip()

    if raw.startswith("```"):
        raw = raw.replace("```json", "").replace("```", "").strip()

    try:
        memories = json.loads(raw)
        return memories if isinstance(memories, list) else []
    except json.JSONDecodeError:
        print("[memory.extractor] failed to parse extraction output:", raw)
        return []
