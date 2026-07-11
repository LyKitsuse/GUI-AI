import discord
import discord.ext.voice_recv as voice_recv
import collections

class AudioReceiver(voice_recv.AudioSink):
    def __init__(self):
        super().__init__()
        self.audio_buffer = collections.deque(maxlen=1000)

    # By returning False, we tell the library NOT to use its internal Opus decoder
    def wants_opus(self) -> bool:
        return False

    # Receive the raw audio data packet (the library won't try to decode it first)
    def write(self, user: discord.User, data):
        # When wants_opus is False, 'data' usually contains the raw payload
        # or an object we can inspect
        if user is None:
            return
        
        # Log the type of data to see exactly what the library is giving us
        # This will show us why it's failing
        print(f"DEBUG: Data object type: {type(data)}")
        
        # We store the raw packet data
        self.audio_buffer.append(data)

    def cleanup(self):
        self.audio_buffer.clear()
        print("Audio receiver cleaned up.")