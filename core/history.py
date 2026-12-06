"""Short-term memory: the last few messages per channel, kept in RAM only.
No database round-trips on the reply path."""

from collections import defaultdict, deque

import config

MAX_ENTRY_CHARS = 600


class History:
    def __init__(self, maxlen: int | None = None):
        maxlen = maxlen or config.HISTORY_MESSAGES
        self._data: dict[int, deque] = defaultdict(lambda: deque(maxlen=maxlen))

    def add(self, channel_id: int, role: str, content: str):
        self._data[channel_id].append({"role": role, "content": content[:MAX_ENTRY_CHARS]})

    def messages(self, channel_id: int) -> list[dict]:
        return list(self._data.get(channel_id, ()))

    def clear(self, channel_id: int):
        self._data.pop(channel_id, None)
