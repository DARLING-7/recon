"""Thin Gemini wrapper. Every function returns None if there is no API key,
so the rest of Recon can fall back to offline mode."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:  # dotenv is optional
    pass

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
_client = None


def available() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


def _get_client():
    global _client
    if not available():
        return None
    if _client is None:
        from google import genai
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def generate_text(prompt: str, system: str | None = None) -> str | None:
    c = _get_client()
    if c is None:
        return None
    from google.genai import types
    r = c.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system, temperature=0.3),
    )
    return r.text


def generate_json(prompt: str, schema, system: str | None = None):
    """Structured output validated against a pydantic model."""
    c = _get_client()
    if c is None:
        return None
    from google.genai import types
    r = c.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system,
            temperature=0,
            response_mime_type="application/json",
            response_schema=schema,
        ),
    )
    return schema.model_validate_json(r.text)


def embed(texts: list[str]) -> list[list[float]] | None:
    c = _get_client()
    if c is None:
        return None
    r = c.models.embed_content(model=EMBED_MODEL, contents=texts)
    return [e.values for e in r.embeddings]
