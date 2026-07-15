import torch
from silero_vad import load_silero_vad, get_speech_timestamps


model = load_silero_vad()


def has_speech(audio):

    speech = get_speech_timestamps(
        audio,
        model,
        sampling_rate=16000
    )

    return len(speech) > 0