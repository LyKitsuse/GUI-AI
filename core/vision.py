"""Image understanding via the Qwen vision model.

Kept deliberately separate from core/chat.py: the chat model (Llama) never
sees raw image bytes. Instead, this module turns an image into a plain
text description, which gets handed to the chat model as context. That
split is what lets each model do the job it's actually good at.
"""
import base64

import config
from core.llm_client import client


def describe_image(image_bytes: bytes, user_text: str = "") -> str:
    """Ask the vision model to describe/answer about an image.

    Returns a plain text description suitable for inserting into the chat
    model's prompt -- not JSON, not markdown.
    """
    image_b64 = base64.b64encode(image_bytes).decode("utf-8")

    prompt = user_text.strip() or "Describe what's in this image in useful detail."

    response = client.chat.completions.create(
        model=config.VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                    },
                ],
            }
        ],
        temperature=0.2,
    )

    return (response.choices[0].message.content or "").strip()
