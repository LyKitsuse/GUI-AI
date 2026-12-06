"""Long-term memory.

Design goals: cohesive, cheap, and never on the reply path.

- Storage: short standalone facts per user in SQLite.
- Recall (hot path, no LLM): keyword overlap with the current message,
  plus a couple of high-importance "core" facts. A few ms.
- Writing (background): every N turns, one low-priority LLM call extracts
  new facts. It waits until no user-facing request is running.
- Cohesion: the extractor sees what's already known; near-duplicates are
  merged and *reinforced* (importance +1) instead of piling up; each
  user is capped and the weakest/oldest facts are pruned.
"""

import asyncio
import logging
import random
import re
import time
from difflib import SequenceMatcher

import config
from core.db import Database
from core.llm import LLM

log = logging.getLogger("gui.memory")

_STOP = set("""the and for are but not you your yours with that this have has had was were what when
where who why how can could would should will just like about from they them their there then than
its it's i'm i've i'll don't doesn't didn't isn't aren't wasn't can't got get gets going gonna
yeah yes nah okay ok really very much some any all out too also into over more most one""".split())

_LINE = re.compile(r"^\s*[-*•]\s*(?:\[(\d{1,2})\]\s*)?(.+?)\s*$")

EXTRACT_PROMPT = """You maintain GUI's long-term memory about one person: {name}.

Already known:
{known}

Recent conversation:
{convo}

List NEW lasting facts about {name} worth remembering: preferences, projects, skills, personal details, people in their life, ongoing situations, running jokes with GUI.

Rules:
- One fact per line, exactly this format: - [importance 1-10] fact
- Each fact is one short standalone sentence naming {name}, e.g. - [7] {name} is learning Rust.
- Do not repeat anything already known.
- Skip greetings, small talk, one-off questions, and anything about GUI herself.
- If there is nothing new, write exactly: NONE"""


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9']+", text.lower()) if len(w) > 2 and w not in _STOP}


def _similar(a: str, a_tok: set, b: str) -> bool:
    b_tok = _tokens(b)
    if a_tok and b_tok and len(a_tok & b_tok) / len(a_tok | b_tok) >= 0.6:
        return True
    return SequenceMatcher(None, a.lower(), b.lower()).ratio() >= 0.85


class Memory:
    def __init__(self, db: Database, llm: LLM):
        self.db = db
        self.llm = llm
        self._buffers: dict[str, list[tuple[str, str, str]]] = {}
        self._tasks: set[asyncio.Task] = set()

    # ---------- storage ----------

    def add(self, user_id: str, content: str, importance: int = 5) -> bool:
        """Adds a fact. Returns False if it merged into an existing one."""
        content = content.strip().rstrip(".") + "."
        importance = max(1, min(10, importance))
        tokens = _tokens(content)

        for row in self.db.query("SELECT id, content, importance FROM memories WHERE user_id=?", (user_id,)):
            if _similar(content, tokens, row["content"]):
                self.db.execute(
                    "UPDATE memories SET importance=? WHERE id=?",
                    (min(10, max(row["importance"], importance) + 1), row["id"]),
                )
                return False

        self.db.execute(
            "INSERT INTO memories (user_id, content, importance, created_at) VALUES (?,?,?,?)",
            (user_id, content, importance, time.time()),
        )
        self._prune(user_id)
        return True

    def _prune(self, user_id: str):
        (count,) = tuple(self.db.query("SELECT COUNT(*) FROM memories WHERE user_id=?", (user_id,))[0])
        excess = count - config.MEMORY_MAX_PER_USER
        if excess > 0:
            self.db.execute(
                """DELETE FROM memories WHERE id IN (
                     SELECT id FROM memories WHERE user_id=?
                     ORDER BY importance ASC, id ASC LIMIT ?)""",
                (user_id, excess),
            )

    def all(self, user_id: str):
        return self.db.query(
            "SELECT content, importance FROM memories WHERE user_id=? ORDER BY importance DESC, id DESC",
            (user_id,),
        )

    def clear(self, user_id: str) -> int:
        self._buffers.pop(user_id, None)
        return self.db.execute("DELETE FROM memories WHERE user_id=?", (user_id,))

    # ---------- recall (hot path: no LLM, no network) ----------

    def recall(self, user_id: str, query: str, limit: int | None = None) -> list[str]:
        limit = limit or config.MEMORY_RECALL_LIMIT
        rows = self.db.query("SELECT id, content, importance FROM memories WHERE user_id=?", (user_id,))
        if not rows:
            return []

        q = _tokens(query)
        scored = [(len(q & _tokens(r["content"])), r) for r in rows]

        matched = sorted((s for s in scored if s[0] > 0),
                         key=lambda s: (s[0] * 3 + s[1]["importance"]), reverse=True)[:limit]
        core_slots = min(2, limit - len(matched))
        core = sorted((s for s in scored if s[0] == 0),
                      key=lambda s: (s[1]["importance"], s[1]["id"]), reverse=True)[:core_slots]

        chosen = [r for _, r in matched + core]
        if chosen:
            marks = ",".join("?" * len(chosen))
            self.db.execute(f"UPDATE memories SET last_used=? WHERE id IN ({marks})",
                            (time.time(), *[r["id"] for r in chosen]))
        return [r["content"] for r in chosen]

    def sample(self, user_id: str, k: int = 4) -> list[str]:
        """A few important facts, randomly picked. Used for random DMs."""
        rows = self.db.query(
            "SELECT content FROM memories WHERE user_id=? ORDER BY importance DESC, id DESC LIMIT 12",
            (user_id,),
        )
        facts = [r["content"] for r in rows]
        return random.sample(facts, min(k, len(facts)))

    # ---------- writing (background) ----------

    def observe(self, user_id: str, name: str, user_text: str, reply: str):
        """Call after every reply. Buffers the exchange and, every N turns,
        kicks off background extraction. Returns immediately."""
        if len(user_text.strip()) < 8:
            return
        buf = self._buffers.setdefault(user_id, [])
        buf.append((name, user_text, reply))
        if len(buf) < config.MEMORY_EXTRACT_EVERY_N_TURNS:
            return

        batch, self._buffers[user_id] = buf, []
        task = asyncio.create_task(self._extract(user_id, name, batch))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _extract(self, user_id: str, name: str, batch):
        try:
            known = [r["content"] for r in self.all(user_id)[:30]]
            convo = "\n".join(f"{n}: {u}\nGUI: {r}" for n, u, r in batch)
            prompt = EXTRACT_PROMPT.format(
                name=name,
                known="\n".join(f"- {k}" for k in known) or "(nothing yet)",
                convo=convo,
            )
            raw = await self.llm.chat(
                [{"role": "user", "content": prompt}],
                max_tokens=300, temperature=0.2, background=True,
            )
            added = 0
            for fact, importance in self.parse(raw)[:5]:
                added += self.add(user_id, fact, importance)
            log.info("memory: %d new fact(s) for %s", added, name)
        except Exception as e:
            log.warning("memory extraction failed: %s", e)

    @staticmethod
    def parse(raw: str) -> list[tuple[str, int]]:
        if not raw or raw.strip().upper().startswith("NONE"):
            return []
        facts = []
        for line in raw.splitlines():
            m = _LINE.match(line)
            if not m:
                continue
            text = m.group(2).strip()
            if len(text) < 8 or text.upper() == "NONE":
                continue
            facts.append((text, int(m.group(1)) if m.group(1) else 5))
        return facts
