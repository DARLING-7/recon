"""HTTP API for the UI. Run: uvicorn recon.api:app --reload --port 8000"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import llm, store
from .harness import handle
from .knowledge import get_kb

app = FastAPI(title="Recon API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])


class AskBody(BaseModel):
    question: str
    user: str = "maya"


@app.get("/api/events")
def events(limit: int = 100):
    return store.list_events(limit)


@app.get("/api/stats")
def stats():
    return {**store.stats(), "llm": "gemini" if llm.available() else "offline"}


@app.get("/api/policies")
def policies():
    return [vars(c) for c in get_kb().chunks]


@app.post("/api/ask")
def ask(body: AskBody):
    return handle(body.question, user=body.user, source="ui")
