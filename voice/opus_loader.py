# voice/opus_loader.py
#
# The old bot.py hardcoded discord.opus.load_opus(r"C:\opus\libopus.dll")
# at import time, which only worked on that one Windows machine. This
# tries ctypes' normal library search first, then falls back to a short
# list of common install locations per platform.

import ctypes.util
import platform

import discord


def ensure_opus_loaded():
    if discord.opus.is_loaded():
        return

    lib_name = ctypes.util.find_library("opus")
    if lib_name:
        try:
            discord.opus.load_opus(lib_name)
            if discord.opus.is_loaded():
                return
        except OSError:
            pass

    system = platform.system()

    if system == "Windows":
        candidates = [r"C:\opus\libopus.dll", "libopus-0.dll", "opus.dll"]
    elif system == "Darwin":
        candidates = ["/opt/homebrew/lib/libopus.dylib", "/usr/local/lib/libopus.dylib"]
    else:
        candidates = ["libopus.so.0", "libopus.so"]

    for candidate in candidates:
        try:
            discord.opus.load_opus(candidate)
            if discord.opus.is_loaded():
                return
        except OSError:
            continue

    print(
        "[voice] WARNING: could not auto-load libopus. Voice features will "
        "not work until it's installed (e.g. 'apt install libopus0' on "
        "Linux, or a libopus dll/dylib on your PATH), or you set an "
        "explicit path in voice/opus_loader.py."
    )
