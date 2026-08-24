# core/context.py
#
# "Awareness": a short factual block telling the model where a message
# is coming from — server, channel, who's in the VC with the speaker,
# etc. Kept separate from memory/study context so it's easy to reuse
# from both the text-message path and the live-voice path.

import discord


def build_awareness(message: discord.Message) -> str:
    lines = []

    if message.guild:
        lines.append(f"Server: {message.guild.name}")

        channel_name = getattr(message.channel, "name", None)
        if channel_name:
            lines.append(f"Channel: #{channel_name}")

        member = message.guild.get_member(message.author.id)
        voice_state = member.voice if member else None

        if voice_state and voice_state.channel:
            vc = voice_state.channel
            others = [
                m.display_name
                for m in vc.members
                if not m.bot and m.id != message.author.id
            ]
            lines.append(f"User is currently in voice channel: {vc.name}")
            if others:
                lines.append(f"Also in that VC: {', '.join(others)}")
    else:
        lines.append("This is a Direct Message.")

    lines.append(
        f"Speaking user: {message.author.display_name} (@{message.author.name})"
    )

    return "\n".join(lines)


def build_vc_awareness(voice_channel: discord.VoiceChannel) -> str:
    members = [m.display_name for m in voice_channel.members if not m.bot]

    return (
        f"You are currently live in voice channel: {voice_channel.name}\n"
        f"People in the call: {', '.join(members) if members else 'just this user'}"
    )
