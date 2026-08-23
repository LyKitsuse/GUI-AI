"""
Per-user Opus decoder.

discord.py's built-in `discord.opus.Decoder` keeps internal state used for
packet-loss concealment, so each speaking user needs their own decoder
instance rather than sharing one globally across everyone in the channel.
"""
import discord


class OpusDecoder:
    def __init__(self):
        # user_id -> discord.opus.Decoder
        self._decoders = {}

    def _get_decoder(self, user_id):
        if user_id not in self._decoders:
            self._decoders[user_id] = discord.opus.Decoder()

        return self._decoders[user_id]

    def decode(self, user_id, opus_packet: bytes) -> bytes:
        """Decode a single Opus packet for a specific user into 48kHz stereo PCM."""
        decoder = self._get_decoder(user_id)

        return decoder.decode(opus_packet, fec=False)

    def reset(self, user_id):
        self._decoders.pop(user_id, None)
