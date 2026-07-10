import discord
import os
from discord import app_commands

from dotenv import load_dotenv
from ai import ask_ai

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

# Create Discord client
intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

tree = app_commands.CommandTree(client)

@client.event
async def on_ready():
    await tree.sync()
    print(f"Logged in as {client.user}")


@client.event
async def on_message(message):

    # Ignore the bot itself
    if message.author == client.user:
        return

    # If DM: always respond
    if isinstance(message.channel, discord.DMChannel):

        async with message.channel.typing():
            reply = ask_ai(message.content)

        await message.channel.send(reply)
        return

    # If server: only respond when mentioned
    if client.user in message.mentions:

        clean_message = message.content

        for mention in message.mentions:
            clean_message = clean_message.replace(
                f"<@{mention.id}>",
                ""
            )

        clean_message = clean_message.strip()

        async with message.channel.typing():
            reply = ask_ai(clean_message)

        await message.channel.send(reply)

@tree.command(name="ping", description="Replies with pong")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong!")

@tree.command(name="summon", description="Summons the AI into your voice channel")
async def summon(interaction: discord.Interaction):

    if not interaction.user.voice:
        await interaction.response.send_message(
            "You need to be in a voice channel first!"
        )
        return

    voice_channel = interaction.user.voice.channel

    await voice_channel.connect()

    await interaction.response.send_message(
        f"Summoned into {voice_channel.name}!"
    )


client.run(TOKEN)