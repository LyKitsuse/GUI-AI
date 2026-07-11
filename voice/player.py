import discord
from .tts import generate_voice


async def speak(vc, text):

    audio_file = await generate_voice(text)

    audio = discord.FFmpegPCMAudio(
        audio_file
    )

    vc.play(audio)