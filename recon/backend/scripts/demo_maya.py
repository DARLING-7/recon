"""Maya's Friday question, end to end, from the command line.
Run from backend/:  python -m scripts.demo_maya
"""
from recon.harness import handle

Q = "I have a fix ready for the billing bug. How do I release on a Friday?"
e = handle(Q, user="maya", source="cli")
print(f"Maya: {Q}\n")
print(f"Matched rules : {[m['id'] for m in e['matched']]}")
print(f"Verdict       : {e['verdict']['severity']} - {e['verdict']['reason']}")
print(f"Action        : {e['action'].upper()}   (mode: {e['mode']})\n")
print(f"Recon:\n{e['reply']}")
