import json
from ai import ask_ai


def extract_memory(conversation):

    prompt = f"""
Extract important long-term memories.

Only remember:
- Preferences
- Personal facts
- Important events

Do not remember:
- Greetings
- Questions
- Temporary things

Return JSON only.

Format:

[
 {{
 "type":"profile",
 "memory":"User likes Minecraft",
 "importance":8
 }}
]


Conversation:

{conversation}

"""


    result = ask_ai(prompt)


    try:
        return json.loads(result)

    except:
        return []