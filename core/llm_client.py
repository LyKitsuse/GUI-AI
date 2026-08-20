"""Shared OpenAI-compatible client for the local LM Studio server.

Both the chat model (Llama) and the vision model (Qwen) are served by the
same LM Studio instance, so they share one client -- only the `model=`
argument passed at call time differs.
"""
from openai import OpenAI

import config

client = OpenAI(
    base_url=config.LM_STUDIO_BASE_URL,
    api_key=config.LM_STUDIO_API_KEY,
)
