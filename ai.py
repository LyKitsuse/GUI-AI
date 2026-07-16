from openai import OpenAI
import base64
import json
from datetime import datetime

client = OpenAI(
    base_url="http://localhost:1234/v1",
    api_key="lm-studio"
)

with open("personality.txt", "r", encoding="utf-8") as f:
    personality = f.read()


def should_search(user_message: str):

    prompt = f"""
You are an AI deciding whether internet search is needed.

Return ONLY valid JSON.
No markdown.
No explanation.

Format:

If search is needed:
{{
    "search": true,
    "query": "what to search"
}}

If search is not needed:
{{
    "search": false,
    "query": ""
}}

Use search for:
- Current events
- Recent information
- News
- Weather
- Prices
- Sports results
- Things that may have changed
- Information you are unsure about

Do NOT search for:
- Casual conversation
- Personal opinions
- Creative writing
- General knowledge you already know

Reminder intent only applies when the user explicitly asks for a future notification.

Examples of reminders:
- "Remind me tomorrow"
- "Set a reminder for July 31"
- "Don't let me forget to submit my project"

NOT reminders:
- "Look for..."
- "Search for..."
- "Find..."
- "Can you get me..."
- "Give me information about..."
- Anything that doesn't remotely asks to be reminded

Reminder management:

If the user says:
- "delete my reminder"
- "remove my reminder"
- "cancel my reminder"
- "forget my reminder"

find the matching reminder and remove it.

Do not remove memories when the user is talking about reminders.

User message:
{user_message}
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

    import json

    result = response.choices[0].message.content.strip()

    print("[Search Decision Raw]")
    print(result)

    try:
        decision = json.loads(result)

    except json.JSONDecodeError:
        print("Search decision failed, defaulting to no search")

        decision = {
            "search": False,
            "query": ""
        }

    return decision


def ask_ai(text, image_bytes=None, web_results=""):
    now = datetime.now()

    user_content = []

    prompt = text

    if web_results:
        prompt += f"""

The following information was retrieved from a web search.

Use it only if it is relevant and helpful.

Web Search Results:
{web_results}
"""

    user_content.append({
        "type": "text",
        "text": prompt
    })


    if image_bytes:
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")

        user_content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:image/png;base64,{image_base64}"
            }
        })


    messages = [
        {
            "role": "system",
            "content": f"""
{personality}

Current Date: {now.strftime('%A, %B %d, %Y')}
Current Time: {now.strftime('%I:%M %p')}

You must analyze the user's request and return ONLY valid JSON.

Do not use markdown.
Do not add explanations outside the JSON.

Format:

{{
    "reply": "your normal response to the user",

    "reminder": {{
        "create": false,
        "time": "",
        "message": ""
    }},

    "search": {{
        "needed": false,
        "query": ""
    }}
}}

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
Use \n instead of actual line breaks.
The entire response must be valid JSON parseable by Python json.loads().

Always keep the reply in GUI-sama's personality.
"""
        },
        {
            "role": "user",
            "content": user_content
        }
    ]


    response = client.chat.completions.create(
        model="qwen/qwen3-vl-8b",
        messages=messages
    )

    result = response.choices[0].message.content.strip()

    # Remove markdown fences if Qwen adds them
    if result.startswith("```"):
        result = result.replace("```json", "")
        result = result.replace("```", "")
        result = result.strip()

    print("[AI RAW]")
    print(result)

    return result