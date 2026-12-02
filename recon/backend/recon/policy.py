"""Guardrails layer, step 2: decide what to do. Plain code, not the model.

Keeping this deterministic is the point: the model can suggest, but only this
table decides whether a person is blocked, warned, asked or let through.
"""
from typing import Literal

from .judge import Verdict
from .knowledge import Chunk

Action = Literal["allow", "note", "ask", "warn", "block"]

ACTION_HELP = {
    "allow": "No Northwind rule is affected. Answer normally, grounded in company context.",
    "note": "Minor friction. Answer, and mention the relevant rule.",
    "ask": "A rule might apply. Ask questions before advising.",
    "warn": "This conflicts with a rule. Explain, and give the compliant path.",
    "block": "This breaks a hard rule. Withhold the unsafe instruction until the condition is met.",
}


def decide(v: Verdict, rules: dict[str, Chunk]) -> Action:
    if v.needs_clarification and not v.conflict:
        return "ask"
    if not v.conflict or v.severity == "none":
        return "allow"
    hard = any(rules[i].hard for i in v.rule_ids if i in rules)
    if v.severity == "high" and hard and v.intent_to_act_now:
        return "block"
    if v.severity in ("high", "medium"):
        return "warn"
    return "note"
