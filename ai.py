from openai import OpenAI
import base64
import json
from datetime import datetime
import re

try:
    from json_repair import repair_json
    HAS_JSON_REPAIR = True
except ImportError:
    HAS_JSON_REPAIR = False


def _normalize(result, fallback):
    if not isinstance(result, dict):
        return fallback
    return {
        "reply": result.get("reply", fallback["reply"]),
        "reminder": result.get("reminder", fallback["reminder"]),
        "search": result.get("search", fallback["search"])
    }


def parse_ai_response(raw_reply: str) -> dict:
    """
    Robustly parse the model's JSON output.
    Never returns raw/malformed text to the caller.
    """

    fallback = {
        "reply": "ugh, my brain just glitched. say that again?",
        "reminder": {"create": False, "time": "", "message": ""},
        "search": {"needed": False, "query": ""}
    }

    if not raw_reply:
        return fallback

    text = raw_reply.strip()

    if text.startswith("```"):
        text = text.replace("```json", "").replace("```", "").strip()

    # Trim to the outer {...} block, dropping any prose
    # the model added before or after the JSON
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        fallback["reply"] = text
        return fallback

    candidate = text[start:end + 1]

    # Attempt 1: strict parse
    try:
        return _normalize(json.loads(candidate), fallback)
    except json.JSONDecodeError:
        pass

    # Attempt 2: repair library (fixes unescaped quotes, trailing commas, etc.)
    if HAS_JSON_REPAIR:
        try:
            return _normalize(json.loads(repair_json(candidate)), fallback)
        except Exception:
            pass

    # Attempt 3: last resort, pull just the reply text out with regex
    match = re.search(r'"reply"\s*:\s*"(.*?)"\s*,\s*"reminder"', candidate, re.DOTALL)
    if match:
        fallback["reply"] = match.group(1).replace('\\"', '"').replace("\\n", "\n")
        return fallback

    print("JSON parsing totally failed, raw text:", raw_reply)
    return fallback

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

Reminder:
- Set reminder.create to true only when the user explicitly asks to be reminded in the future.
- The "time" field MUST be in this exact format: YYYY-MM-DD HH:MM (24-hour clock). No other format is allowed.
- Use the Current Date and Current Time above to resolve relative expressions like "tomorrow", "in 2 hours", "next Friday".
- If the user gives a time with no date, assume today — or tomorrow if that time has already passed today.
- Do not treat "search for", "look up", "find", or "give me information about" as reminders.

CRITICAL OUTPUT RULES:
- Output ONLY the JSON object. Nothing before it, nothing after it.
- Do not restate or repeat your reply as plain text outside the JSON.
- Your response must start with {{ and end with }}.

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