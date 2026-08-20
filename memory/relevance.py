"""A very small keyword-overlap relevance scorer.

This is the piece that satisfies "consistent memory, but not included in
every prompt": rather than pulling in an embeddings model, a cheap
word-overlap heuristic decides whether a stored memory has anything to do
with what's being said right now. If nothing overlaps, no memory block
gets added to the prompt at all for that turn.
"""
import re

_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "i", "you", "he", "she",
    "it", "we", "they", "to", "of", "in", "on", "for", "and", "or", "do",
    "does", "did", "my", "your", "me", "what", "how", "with", "that",
    "this", "be", "am", "im", "so", "but", "not", "can", "will", "just",
}


def _tokenize(text: str) -> set:
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 2}


def select_relevant(message: str, memories, max_items: int = 3, min_overlap: int = 1):
    """memories: iterable of (content, importance) tuples.

    Returns a list of memory content strings, most relevant first.
    """
    message_tokens = _tokenize(message)
    if not message_tokens:
        return []

    scored = []
    for content, importance in memories:
        overlap = len(message_tokens & _tokenize(content))
        if overlap >= min_overlap:
            scored.append((overlap, importance, content))

    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [content for _, _, content in scored[:max_items]]
