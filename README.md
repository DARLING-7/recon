# Recon

Recon wraps an LLM in a harness that knows how Northwind works. People reach it only through an MCP server, so it works inside the tools they already use (Claude Desktop, Claude Code, Cursor).

Maya asks "how do I release on a Friday?" Instead of "just merge to main", Recon finds rule RP-2, holds back the unsafe answer, gives her the compliant path, and asks her one question so she understands why the rule exists.

## How it works

```
Claude Desktop / Cursor / Claude Code
            |  MCP (stdio)
            v
   +---------------------------+
   |  Recon MCP server         |  tools: ask_recon, check_plan, explain_policy, recent_activity
   +---------------------------+
            |
            v
   Harness (recon/harness.py)
     1. Retrieve   BM25 + Gemini embeddings over Northwind pages  (knowledge.py)
     2. Judge      LLM returns a structured verdict (JSON)        (judge.py)
     3. Decide     plain code picks allow / note / ask / warn / block (policy.py)
     4. Coach      reply is built from the decision, not the user's wish (coach.py)
     5. Log        every event is written for the UI              (store.py)
            |
            v
   FastAPI (recon/api.py)  <--  React screen (frontend/)
```

### What "controlling" an LLM means here
A prompt is a request the model can ignore. A harness is code the model cannot skip:
- Company knowledge is retrieved by code, so the model never answers from guesswork about our process.
- The model only *judges*. The decision (block, warn, ask) is a deterministic table, so it is testable and auditable.
- The unsafe answer is never requested from the model, so it cannot leak out. The model is asked for the coaching reply for the chosen action.
- Rule IDs returned by the judge are checked against the retrieved list, so hallucinated rules are dropped.

## The three layers

### Guardrails (built)
`judge.py` + `policy.py`.

| Verdict | Action | Example |
|---|---|---|
| No rule affected | allow | "How many days of leave do I get?" |
| Minor friction | note | Answer, mention the rule |
| Rule might apply, key fact missing | ask | "Release the fix" with no day given |
| Conflicts with a rule | warn | Billing change, no second reviewer |
| Hard rule about to be broken | block | Friday release without on-call sign-off |

Hard rules are marked `(HARD RULE)` in the Northwind pages, so adding one is a text edit.

### Behaviour (lightly built, approach)
`coach.py` already forces a pattern: name the rule and the why, give the compliant path, ask one reasoning question, ask the person to explain the rule back. Next: track which rules each person keeps hitting and switch from telling to asking as they improve; add a "teach-back" tool that grades their explanation.

### Safety (approach only)
- Secrets and customer data (AI-2): add a regex and entropy scan that runs before any text reaches the LLM and redacts it.
- Prompt injection: judge prompt already ignores instructions inside the request; add a separate classifier on tool inputs and retrieved pages.
- Output checks: reject a coach reply that contradicts a retrieved hard rule (second LLM call or string checks).
- Audit trail and per-user rate limits.

## Run it

Backend (Python 3.10+):
```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # add GEMINI_API_KEY (optional)
python -m scripts.demo_maya                            # Maya's question in the terminal
python -m unittest discover -s tests -t .              # tests (run offline)
uvicorn recon.api:app --port 8000                      # API for the UI
```
Without a Gemini key Recon runs in **offline mode**: BM25 retrieval, a rule-based judge and templated coaching. The flow is identical; Gemini makes the judging and the reply more general.

Frontend:
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Connect to your AI tool (replace the absolute paths):
- Claude Desktop: copy `claude_desktop_config.example.json` into your Claude Desktop config.
- Claude Code: `claude mcp add recon -e PYTHONPATH=/abs/path/recon/backend -- /abs/path/recon/backend/.venv/bin/python -m recon.mcp_server`

Then ask: "Use Recon: I have a fix ready, how do I release on a Friday?" and open the UI to see the event.

## The UI
One screen: ask box, live feed of what Recon decided (filterable), and a detail panel with the request, the verdict, which Northwind rules were found and which conflicted, and the reply. Zustand holds the selection and filter; TanStack Query polls the API and runs the ask mutation.
Note: `frontend/src/components/ui.tsx` wraps Button, Badge, Card and Textarea. Swap those bodies for beui Pro components (I did not have access to the package when building).

## What I tried and dropped
- Putting everything in one big system prompt: the model still answers from its own habits.
- An LLM deciding the action directly: harder to test; moved to `policy.py`.
- A vector database: unnecessary for a few dozen rules; hybrid search in memory is enough.
- Hard-blocking everything: people route around it. Block is reserved for hard rules plus intent to act now.

## Next steps
1. Real Northwind sources (wiki, Slack decisions, goals docs) with sync and freshness.
2. Per-person learning profile (Behaviour layer).
3. Safety scanner for secrets before the LLM call.
4. Evaluation set of 50+ tricky requests with expected actions, run in CI.
5. Approval flow: Recon pings the on-call engineer in Slack and unblocks when they approve.
6. Auth and per-team policies.
