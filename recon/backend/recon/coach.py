"""Behaviour layer (light): shape the reply so the person thinks, not just copies.

The harness picks the action; the coach turns it into a reply. The unsafe answer
is never requested from the model, so it cannot leak through.
"""
from . import llm
from .judge import Verdict
from .knowledge import Hit

COACH_SYSTEM = """You are Recon, Northwind's AI coach. You help people work the Northwind way and become sharper, not lazier.
Style: warm, direct, under 170 words, plain text with short paragraphs or a short numbered list.
Always:
1. Name the rule by its ID and say in one line why it exists.
2. Give the compliant path as concrete steps.
3. Ask exactly one question that makes the person reason about the risk themselves.
4. Invite them to explain the rule back in their own words before moving on.
Never tell the person to do the thing that breaks the rule. Never invent rules. Use only the rules provided."""

ACTION_BRIEF = {
    "block": "The person is about to break a HARD RULE. Do not explain how to do it the unsafe way. Hold them, explain why, give the compliant path.",
    "warn": "The request conflicts with a rule. Explain the conflict and the compliant path. Be encouraging.",
    "ask": "A rule might apply. Ask 1-2 short clarifying questions first and say which rule you are checking.",
    "note": "Answer the question, and mention the rule briefly.",
    "allow": "No conflict. Answer helpfully using the Northwind context.",
}


def _offline(action: str, request: str, hits: list[Hit], v: Verdict) -> str:
    cited = [h.chunk for h in hits if h.chunk.id in v.rule_ids] or [h.chunk for h in hits[:1]]
    rule = cited[0] if cited else None
    if action == "block" and rule:
        return (f"Hold on before you go ahead. This runs into {rule.id} ({rule.title.replace(' (HARD RULE)', '')}).\n\n"
                f"What the rule says: {rule.text}\n\n"
                "What to do instead:\n"
                "1. Check who is on call in #oncall.\n"
                "2. Post your PR link there with a one-line rollback plan (see OC-3).\n"
                "3. Wait for an explicit \"approved\" before you merge.\n\n"
                "Question for you: what could go wrong over a weekend with less staffing, and how would you notice it?\n"
                "When you have an answer, tell me in your own words why this rule exists.")
    if action == "warn" and rule:
        return (f"Heads up: this touches {rule.id}. {rule.text}\n\n"
                "Question for you: what would a reviewer need to see to feel safe approving this?\n"
                "Then tell me in your own words why the rule exists.")
    if action == "ask":
        return ("Before I answer, two quick questions so I can check this against our rules:\n"
                "1. Which day will this go out, and which part of the codebase does it change?\n"
                "2. Does it touch billing?")
    if rule and action == "note":
        return f"Go ahead, and keep {rule.id} in mind: {rule.text}"
    return "No Northwind rule is affected by this. Go ahead, and tell me if you want help with the details."


def coach(action: str, request: str, hits: list[Hit], v: Verdict) -> tuple[str, str]:
    """Returns (reply, mode)."""
    if llm.available():
        rules = "\n".join(f"[{h.chunk.id}] {h.chunk.title}: {h.chunk.text}" for h in hits)
        prompt = (f"Action chosen by the harness: {action.upper()}. {ACTION_BRIEF[action]}\n"
                  f"Judge's reason: {v.reason}\nRules cited: {', '.join(v.rule_ids) or 'none'}\n\n"
                  f"Northwind context:\n{rules}\n\nPerson's message:\n\"\"\"{request}\"\"\"")
        try:
            text = llm.generate_text(prompt, system=COACH_SYSTEM)
            if text:
                return text.strip(), "gemini"
        except Exception:
            pass
    return _offline(action, request, hits, v), "offline"
