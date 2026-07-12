import json
from ai import client


def extract_reminder(text):

    prompt = f"""
Determine if the user wants to create a reminder.

Return ONLY JSON.

If it is a reminder:

{{
    "reminder": true,
    "time": "HH:MM",
    "message": "reminder content"
}}

If it is not:

{{
    "reminder": false
}}

User message:
{text}
"""

    response = client.chat.completions.create(
        model="qwen/qwen3-vl-8b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0
    )

    result = response.choices[0].message.content.strip()

    try:
        return json.loads(result)

    except json.JSONDecodeError:
        return {
            "reminder": False
        }