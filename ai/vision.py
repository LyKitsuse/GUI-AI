# ai/vision.py
#
# Image analysis runs on VISION_MODEL, deliberately separate from
# CHAT_MODEL. A vision-capable model doesn't always follow personality
# and JSON-format instructions well, so instead of sending the image to
# the dialogue model directly, we get a plain factual description here
# and hand that description to CHAT_MODEL as ordinary text.

import base64

import config
from ai.client import client

VISION_SYSTEM_PROMPT = """You are an image analysis assistant.
Describe what is in the image factually and in detail: characters,
objects, text, art style, colors, and any notable traits (hair,
clothing, accessories, symbols, etc). Do not roleplay and do not add
personality or jokes — just describe what you see so another assistant
can use your description to react to it naturally."""


def describe_image(image_bytes: bytes, user_text: str = "") -> str:
    """Returns a plain-text description of the image. Runs synchronously
    — call it from a worker thread if you're inside an event loop."""

    image_b64 = base64.b64encode(image_bytes).decode("utf-8")
    user_prompt = user_text.strip() or "Describe this image in detail."

    messages = [
        {"role": "system", "content": VISION_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": user_prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                },
            ],
        },
    ]

    response = client.chat.completions.create(
        model=config.VISION_MODEL,
        messages=messages,
    )

    return response.choices[0].message.content.strip()
