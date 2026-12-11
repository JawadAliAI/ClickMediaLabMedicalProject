"""Hybrid retrieval over medai/chat/knowledge/*.md.

BM25 (implemented here, no dependency) over section-level chunks, optionally fused with
OpenAI text-embedding-3-small cosine similarity (embeddings cached on disk). Returns citations
as {doc_id, section}.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from collections import Counter
from pathlib import Path

KB_DIR = Path(__file__).resolve().parent / "knowledge"
CACHE = KB_DIR / ".embeddings_cache.json"
EMBED_MODEL = "text-embedding-3-small"
_TOK = re.compile(r"[a-z0-9]+")
_chunks: list[dict] | None = None


def _tok(s: str) -> list[str]:
    return _TOK.findall(s.lower())


def load_chunks() -> list[dict]:
    global _chunks
    if _chunks is not None:
        return _chunks
    out = []
    for p in sorted(KB_DIR.glob("*.md")):
        txt = p.read_text(encoding="utf-8")
        meta = {}
        if txt.startswith("---"):
            head, _, txt = txt[3:].partition("\n---")
            for line in head.strip().splitlines():
                k, _, v = line.partition(":")
                meta[k.strip()] = v.strip()
        doc_id = meta.get("doc_id", p.stem)
        for sec in re.split(r"\n(?=## )", txt):
            sec = sec.strip()
            if not sec.startswith("## "):
                continue
            title = sec.splitlines()[0][3:].strip()
            m = re.search(r"\[([a-z0-9_]+)\]$", title)
            out.append({"doc_id": doc_id, "section": title, "text": sec, "version": meta.get("version"),
                        "source": meta.get("source"), "biomarker_id": m.group(1) if m else None,
                        "specialty": meta.get("title", "").replace("Biomarkers - ", "") if doc_id.startswith("biomarkers_") else None,
                        "tokens": _tok(sec)})
    _chunks = out
    return out


def _bm25(query: str, chunks: list[dict], k1=1.5, b=0.75) -> list[float]:
    q = _tok(query)
    N = len(chunks) or 1
    avg = sum(len(c["tokens"]) for c in chunks) / N
    df = Counter(t for c in chunks for t in set(c["tokens"]))
    scores = []
    for c in chunks:
        tf = Counter(c["tokens"]); L = len(c["tokens"])
        s = 0.0
        for t in q:
            if t in tf:
                idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * L / avg))
        scores.append(s)
    return scores


def _embed_scores(query: str, chunks: list[dict]) -> list[float] | None:
    if os.getenv("MEDAI_CHAT_EMBEDDINGS", "1") != "1" or not os.getenv("OPENAI_API_KEY"):
        return None
    try:
        from openai import OpenAI
        client = OpenAI()
        cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
        keys = [hashlib.sha256(c["text"].encode()).hexdigest()[:24] for c in chunks]
        todo = [(k, c["text"]) for k, c in zip(keys, chunks) if k not in cache]
        for i in range(0, len(todo), 100):
            batch = todo[i:i + 100]
            r = client.embeddings.create(model=EMBED_MODEL, input=[t[:6000] for _, t in batch])
            for (k, _), d in zip(batch, r.data):
                cache[k] = d.embedding
        if todo:
            CACHE.write_text(json.dumps(cache))
        qv = client.embeddings.create(model=EMBED_MODEL, input=[query]).data[0].embedding
        qn = math.sqrt(sum(x * x for x in qv))
        out = []
        for k in keys:
            v = cache[k]
            out.append(sum(a * b for a, b in zip(qv, v)) / (qn * math.sqrt(sum(x * x for x in v)) or 1))
        return out
    except Exception:
        return None  # embeddings are optional; BM25 still answers


def search(query: str, k: int = 4, specialty: str | None = None, biomarker_id: str | None = None,
           use_embeddings: bool = True) -> list[dict]:
    chunks = load_chunks()
    if biomarker_id:
        sel = [c for c in chunks if c["biomarker_id"] == biomarker_id] or chunks
    elif specialty:
        sp = specialty.lower()
        sel = [c for c in chunks if c["specialty"] is None or sp in c["specialty"].lower()] or chunks
    else:
        sel = chunks
    bm = _bm25(query, sel)
    emb = _embed_scores(query, sel) if use_embeddings else None
    mx = max(bm) or 1.0
    fused = [(s / mx) * (0.5 if emb else 1.0) + ((emb[i] * 0.5) if emb else 0.0) for i, s in enumerate(bm)]
    order = sorted(range(len(sel)), key=lambda i: -fused[i])[:max(1, min(k, 8))]
    return [{"doc_id": sel[i]["doc_id"], "section": sel[i]["section"], "version": sel[i]["version"],
             "score": round(fused[i], 4), "text": sel[i]["text"][:1500]} for i in order if fused[i] > 0]
