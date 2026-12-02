"""Recon MCP server (stdio). Add it to Claude Desktop, Claude Code or Cursor.

Never print to stdout here: stdout carries the MCP protocol.
"""
from mcp.server.fastmcp import FastMCP

from . import store
from .harness import handle
from .knowledge import get_kb

mcp = FastMCP("recon")


def _format(e: dict) -> str:
    rules = ", ".join(e["verdict"]["rule_ids"]) or "none"
    return f"[Recon {e['action'].upper()} | rules: {rules}]\n\n{e['reply']}"


@mcp.tool()
def ask_recon(question: str, user: str = "anonymous") -> str:
    """Ask a question about how to do something at Northwind (releases, reviews, on-call, AI use).
    Recon checks it against company rules and goals first, and coaches you if it does not fit.
    Use this BEFORE answering any 'how do we do X here' question."""
    return _format(handle(question, user=user, source="mcp:ask_recon"))


@mcp.tool()
def check_plan(plan: str, user: str = "anonymous") -> str:
    """Check a plan or action you are about to take (for example 'merge the billing fix now')
    against Northwind's rules. Returns allow, warn or block with the reason."""
    return _format(handle(f"I am about to do this: {plan}", user=user, source="mcp:check_plan"))


@mcp.tool()
def explain_policy(rule_id: str) -> str:
    """Explain one Northwind rule, goal or decision by ID, for example RP-2 or G-1."""
    c = get_kb().by_id.get(rule_id.strip().upper())
    if not c:
        return f"No rule with ID {rule_id}. Known IDs: {', '.join(sorted(get_kb().by_id))}"
    return f"{c.id} {c.title} (from {c.source}){' [hard rule]' if c.hard else ''}\n{c.text}"


@mcp.tool()
def recent_activity(limit: int = 5) -> str:
    """Show Recon's most recent decisions (what it caught and why)."""
    rows = store.list_events(limit)
    if not rows:
        return "No activity yet."
    return "\n".join(f"{r['ts']} {r['user']}: {r['action']} ({', '.join(r['verdict']['rule_ids']) or 'no rule'}) - {r['request'][:70]}" for r in rows)


if __name__ == "__main__":
    mcp.run()
