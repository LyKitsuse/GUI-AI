"""Downscales attached images before they go to the vision model.
Smaller image = fewer vision tokens = much lower latency."""

import asyncio
import io
import logging

import config

log = logging.getLogger("gui.images")


def first_image(message):
    for a in message.attachments:
        if a.content_type and a.content_type.startswith("image/"):
            return a
    return None


def _shrink(data: bytes, fallback_mime: str) -> tuple[bytes, str]:
    try:
        from PIL import Image

        img = Image.open(io.BytesIO(data))
        img.thumbnail((config.IMAGE_MAX_SIDE, config.IMAGE_MAX_SIDE))
        if img.mode != "RGB":
            img = img.convert("RGB")
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=85)
        return out.getvalue(), "image/jpeg"
    except Exception as e:  # Pillow missing or unreadable image: send as-is
        log.warning("could not downscale image: %s", e)
        return data, fallback_mime


async def prepare(attachment) -> tuple[bytes, str] | None:
    if attachment.size > config.IMAGE_MAX_BYTES:
        return None
    data = await attachment.read()
    mime = (attachment.content_type or "image/png").split(";")[0]
    return await asyncio.to_thread(_shrink, data, mime)
