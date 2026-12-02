"""Event log shared by the MCP server and the API (they run as separate processes),
so events are kept in a JSON-lines file instead of memory."""
import json
import os
from collections import Counter
from pathlib import Path

PATH = Path(os.getenv("RECON_EVENTS", Path(__file__).resolve().parent.parent / "data" / "events.jsonl"))


def append(event: dict) -> None:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    with PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")


def list_events(limit: int = 100) -> list[dict]:
    if not PATH.exists():
        return []
    rows = [json.loads(l) for l in PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    return rows[::-1][:limit]


def stats() -> dict:
    rows = list_events(10_000)
    c = Counter(r["action"] for r in rows)
    return {"total": len(rows), **{a: c.get(a, 0) for a in ("allow", "note", "ask", "warn", "block")}}
