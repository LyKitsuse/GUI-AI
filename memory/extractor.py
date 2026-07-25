import json
from ai import client


def extract_memory(conversation):

    prompt = f"""
Extract important long-term memories from this conversation.

Only remember:
- Preferences
- Personal facts
- Important events

Do not remember:
- Greetings
- Questions
- Temporary things

Return ONLY a JSON array. No markdown. No explanation.

If there is nothing worth remembering, return an empty array: []

Format:
[
  {{
    "type": "profile",
    "memory": "User likes Minecraft",
    "importance": 8
  }}
]

Conversation:
{conversation}
"""

    response = client.chat.completions.create(
        model="qwen/qwen3-vl-8b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )

    result = response.choices[0].message.content.strip()

    if result.startswith("```"):
        result = result.replace("```json", "").replace("```", "").strip()

    try:
        data = json.loads(result)
    except json.JSONDecodeError:
        print("Memory extraction failed to parse:", result)
        return []

    if not isinstance(data, list):
        print("Memory extraction returned non-list, ignoring:", data)
        return []

    # Defensive cleanup so a malformed entry can't crash bot.py
    cleaned = []
    for item in data:
        if not isinstance(item, dict) or "memory" not in item:
            continue
        cleaned.append({
            "type": item.get("type", "general"),
            "memory": item["memory"],
            "importance": item.get("importance", 5)
        })

    return cleaned