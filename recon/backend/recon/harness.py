"""The harness: the only path from a person to the LLM.

retrieve -> judge -> decide -> coach -> log
"""
import uuid
from datetime import datetime, timezone, timedelta

from . import store
from .coach import coach
from .judge import judge
from .knowledge import get_kb
from .policy import decide

IST = timezone(timedelta(hours=5, minutes=30))


def handle(request: str, user: str = "anonymous", source: str = "mcp", now: datetime | None = None) -> dict:
    now = now or datetime.now(IST)
    kb = get_kb()
    hits = kb.search(request)
    verdict, judge_mode = judge(request, hits, now)
    action = decide(verdict, kb.by_id)
    reply, coach_mode = coach(action, request, hits, verdict)
    event = {
        "id": uuid.uuid4().hex[:10],
        "ts": now.isoformat(timespec="seconds"),
        "user": user,
        "source": source,
        "request": request,
        "matched": [{"id": h.chunk.id, "title": h.chunk.title, "text": h.chunk.text,
                     "source": h.chunk.source, "hard": h.chunk.hard, "score": h.score} for h in hits],
        "verdict": verdict.model_dump(),
        "action": action,
        "reply": reply,
        "mode": "gemini" if judge_mode == coach_mode == "gemini" else "offline" if judge_mode == coach_mode == "offline" else "mixed",
    }
    store.append(event)
    return event
