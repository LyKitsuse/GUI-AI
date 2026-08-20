"""Voice / Discord VC support -- optional, last priority.

Replaces the original hardcoded `discord.opus.load_opus(r"C:\\opus\\libopus.dll")`
at import time (which crashed the whole bot on any machine without that
exact path) with an opt-in loader driven by OPUS_DLL_PATH in .env. If it's
unset, voice features just stay disabled and everything else works fine.
"""
import ctypes

import discord

import config

_opus_loaded = False


def try_load_opus() -> bool:
    global _opus_loaded

    if not config.OPUS_DLL_PATH:
        print("[voice] OPUS_DLL_PATH not set -- voice features disabled.")
        return False

    try:
        discord.opus.load_opus(config.OPUS_DLL_PATH)
        _opus_loaded = discord.opus.is_loaded()
    except (OSError, ctypes.ArgumentError) as e:
        print(f"[voice] Failed to load opus: {e}")
        _opus_loaded = False

    return _opus_loaded


def opus_ready() -> bool:
    return _opus_loaded
