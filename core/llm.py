"""Thin async wrapper over LM Studio's OpenAI-compatible server.

Two slots: CHAT_MODEL (dialogue) and VISION_MODEL (image -> text).
Background jobs (memory extraction, random DMs) wait until no
user-facing request is in flight, so they never add reply latency."""

import asyncio
import base64
import logging

from openai import AsyncOpenAI

import config
from core.util import clean_reply, trim_loops

log = logging.getLogger("gui.llm")

VISION_SYSTEM = (
    "You are an image analysis tool. Describe the image factually and compactly: "
    "characters, objects, any text, art style, notable traits (hair, clothing, "
    "accessories, symbols). No roleplay, no jokes, no opinions. Max ~120 words."
)


class LLM:
    def __init__(self):
        self.client = AsyncOpenAI(
            base_url=config.LM_STUDIO_BASE_URL,
            api_key=config.LM_STUDIO_API_KEY,
            timeout=config.LLM_TIMEOUT,
            max_retries=1,
        )
        self.last_looped = False
        self._active = 0  # user-facing requests currently in flight

    async def wait_idle(self):
        while self._active:
            await asyncio.sleep(1)

    async def chat(self, messages: list[dict], *, max_tokens: int | None = None,
                   temperature: float | None = None, background: bool = False) -> str:
        if background:
            await self.wait_idle()
        else:
            self._active += 1
        try:
            kwargs = dict(
                model=config.CHAT_MODEL,
                messages=messages,
                temperature=config.CHAT_TEMPERATURE if temperature is None else temperature,
                max_tokens=max_tokens or config.CHAT_MAX_TOKENS,
            )
            if config.CHAT_FREQUENCY_PENALTY:
                kwargs["frequency_penalty"] = config.CHAT_FREQUENCY_PENALTY
            resp = await self.client.chat.completions.create(**kwargs)
            choice = resp.choices[0]
            raw = choice.message.content or ""
            text, looped = trim_loops(clean_reply(raw))
            self.last_looped = looped
            if not text:
                log.warning("empty reply from model (finish_reason=%s, raw=%r)",
                            choice.finish_reason, raw[:200])
            return text
        finally:
            if not background:
                self._active -= 1

    async def describe_image(self, image_bytes: bytes, mime: str, hint: str = "") -> str:
        b64 = base64.b64encode(image_bytes).decode()
        messages = [
            {"role": "system", "content": VISION_SYSTEM},
            {"role": "user", "content": [
                {"type": "text", "text": hint.strip() or "Describe this image."},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
            ]},
        ]
        self._active += 1
        try:
            resp = await self.client.chat.completions.create(
                model=config.VISION_MODEL, messages=messages,
                temperature=0.2, max_tokens=300,
            )
            return clean_reply(resp.choices[0].message.content or "")
        finally:
            self._active -= 1