from openai import OpenAI
import base64

client = OpenAI(
    base_url="http://localhost:1234/v1",
    api_key="lm-studio"
)

with open("personality.txt", "r", encoding="utf-8") as f:
    personality = f.read()


def ask_ai(text, image_bytes=None):

    user_content = []

    # Add text if present
    if text.strip():
        user_content.append({
            "type": "text",
            "text": text
        })

    # Add image if present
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