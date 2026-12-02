"""Northwind knowledge base: load pages, split into rule-sized chunks, retrieve.

Retrieval is hybrid: BM25 (always) + Gemini embeddings (when a key exists),
merged with reciprocal rank fusion. No external vector DB needed at this size.
"""
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from . import llm

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "northwind"
CACHE = Path(__file__).resolve().parent.parent / "data" / ".embeddings.json"
HEADING = re.compile(r"^##\s+([A-Z]+-\d+)\s+(.*)$")
STOP = set("a an the is are was were to of in on for and or how do i can we my it this that with at be".split())


@dataclass
class Chunk:
    id: str
    title: str
    text: str
    source: str
    hard: bool


@dataclass
class Hit:
    chunk: Chunk
    score: float


def tokenize(s: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]


def load_chunks(data_dir: Path = DATA_DIR) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(data_dir.glob("*.md")):
        current = None
        for line in path.read_text(encoding="utf-8").splitlines():
            m = HEADING.match(line)
            if m:
                if current:
                    chunks.append(current)
                title = m.group(2).strip()
                current = Chunk(m.group(1), title, "", path.name, "HARD RULE" in title)
            elif current and line.strip():
                current.text += line.strip() + " "
        if current:
            chunks.append(current)
    for c in chunks:
        c.text = c.text.strip()
    return chunks


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.docs, self.k1, self.b = docs, k1, b
        self.avg = sum(len(d) for d in docs) / max(len(docs), 1)
        df = Counter(t for d in docs for t in set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        out = []
        for d in self.docs:
            tf = Counter(d)
            s = 0.0
            for t in query:
                if t in tf:
                    s += self.idf[t] * tf[t] * (self.k1 + 1) / (
                        tf[t] + self.k1 * (1 - self.b + self.b * len(d) / (self.avg or 1)))
            out.append(s)
        return out


def _cos(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1
    nb = math.sqrt(sum(y * y for y in b)) or 1
    return dot / (na * nb)


class KnowledgeBase:
    def __init__(self, data_dir: Path = DATA_DIR):
        self.chunks = load_chunks(data_dir)
        self.by_id = {c.id: c for c in self.chunks}
        self._texts = [f"{c.id} {c.title}. {c.text}" for c in self.chunks]
        self.bm25 = BM25([tokenize(t) for t in self._texts])
        self._vectors: list[list[float]] | None = None
        self._vectors_tried = False

    def _load_vectors(self):
        if self._vectors_tried:
            return self._vectors
        self._vectors_tried = True
        if not llm.available():
            return None
        key = hashlib.sha256("\n".join(self._texts).encode()).hexdigest()
        try:
            if CACHE.exists():
                cached = json.loads(CACHE.read_text())
                if cached.get("key") == key:
                    self._vectors = cached["vectors"]
                    return self._vectors
            self._vectors = llm.embed(self._texts)
            CACHE.write_text(json.dumps({"key": key, "vectors": self._vectors}))
        except Exception:
            self._vectors = None
        return self._vectors

    def search(self, query: str, k: int = 4) -> list[Hit]:
        fused: dict[int, float] = defaultdict(float)
        bm = self.bm25.scores(tokenize(query))
        for rank, i in enumerate(sorted(range(len(bm)), key=lambda i: -bm[i])):
            if bm[i] > 0:
                fused[i] += 1 / (60 + rank)
        vecs = self._load_vectors()
        if vecs:
            try:
                q = llm.embed([query])[0]
                sims = [_cos(q, v) for v in vecs]
                for rank, i in enumerate(sorted(range(len(sims)), key=lambda i: -sims[i])[:6]):
                    fused[i] += 1 / (60 + rank)
            except Exception:
                pass
        top = sorted(fused.items(), key=lambda kv: -kv[1])[:k]
        return [Hit(self.chunks[i], round(s, 4)) for i, s in top]


_kb: KnowledgeBase | None = None


def get_kb() -> KnowledgeBase:
    global _kb
    if _kb is None:
        _kb = KnowledgeBase()
    return _kb
