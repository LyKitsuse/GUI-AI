from openai import OpenAI
import base64

client = OpenAI(
    base_url="http://localhost:1234/v1",
    api_key="lm-studio"
)

with open("personality.txt", "r", encoding="utf-8") as f:
    personality = f.read()


def should_search(user_message: str) -> bool:
    prompt = f"""
You are an AI deciding whether you need to use the internet.

Reply with ONLY one word:

YES
NO

Use the internet only if the user's request requires:
- Current or recent information
- Facts you may not reliably know
- News
- Weather
- Prices
- Sports results
- Research
- Detailed factual information beyond your knowledge

User:
{user_message}
"""

    response = client.chat.completions.create(
        model="qwen/qwen3-vl-8b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    reply = response.choices[0].message.content.strip().upper()

    print(f"[Search Decision] {reply}")

    return reply == "YES"


def ask_ai(text, image_bytes=None, web_results=""):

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

    response = client.chat.completions.create(
        model="qwen/qwen3-vl-8b",
        messages=[
            {
                "role": "system",
                "content": personality
            },
            {
                "role": "user",
                "content": user_content
            }
        ]
    )

    return response.choices[0].message.content