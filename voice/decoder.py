import discord


class OpusDecoder:

    def __init__(self):
        self.decoder = discord.opus.Decoder()

    def decode(self, packet):
        return self.decoder.decode(
            packet,
            960
        )