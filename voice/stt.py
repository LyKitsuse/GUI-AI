from faster_whisper import WhisperModel


model = WhisperModel(
    "base.en",
    device="cuda",
    compute_type="float16"
)


def transcribe_audio(filename):

    segments, info = model.transcribe(
        filename,
        vad_filter=True
    )

    text = ""

    for segment in segments:
        text += segment.text + " "

    return text.strip()