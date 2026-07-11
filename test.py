import discord

discord.opus.load_opus(
    r"C:\opus\libopus-0.x64.dll"
)

print("Opus loaded:", discord.opus.is_loaded())
print("Opus version:", discord.opus.Encoder.get_opus_version())