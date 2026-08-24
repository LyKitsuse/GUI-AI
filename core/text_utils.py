# core/text_utils.py
import re


def trim_repetition(text: str, max_repeats: int = 2) -> str:
    """Cuts off degenerate output where the model gets stuck looping the
    same sentence(s) — a common failure mode for small local models,
    especially without repetition penalties. Keeps text up through the
    first `max_repeats` occurrences of any repeated sentence, drops the
    rest of the runaway loop."""

    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    if len(sentences) < max_repeats + 1:
        return text

    seen = {}
    out = []

    for sentence in sentences:
        key = sentence.strip().lower()
        if not key:
            continue

        seen[key] = seen.get(key, 0) + 1
        out.append(sentence)

        if seen[key] > max_repeats:
            break

    return " ".join(out).strip()