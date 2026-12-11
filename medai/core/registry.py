"""Biomarker registry access: lookup, alias resolution, unit conversion, reference ranges.

Unit conversions come ONLY from BIOMARKER_REGISTRY.json `units.conversions`.
Semantics of an entry  conversions[K] = {factor, op, from: F}:  value_in_K = value_in_F (op) factor.
"""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path

REG_PATH = Path(__file__).resolve().parent.parent / "registry" / "BIOMARKER_REGISTRY.json"
_lock = threading.Lock()
_cache: dict | None = None


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(s).lower())


def norm_unit(u: str | None) -> str:
    if u is None:
        return ""
    s = str(u).strip().replace("µ", "u").replace("μ", "u").replace("�", "u").replace("mcg", "ug")
    s = s.replace("mc", "u") if s.lower().startswith("mcmol") or s.lower().startswith("mciu") else s
    s = s.replace(" ", "").replace("×", "x").replace("*", "x").replace("^", "")
    s = s.lower().replace("10e9", "109").replace("x109", "109").replace("10e3", "103").replace("x103", "103")
    s = s.replace("thou/ul", "103/ul").replace("k/ul", "103/ul")
    s = s.replace("micromol", "umol").replace("µmol", "umol").replace("iu/ml", "iu/ml")
    return s


def _load() -> dict:
    global _cache
    with _lock:
        if _cache is None:
            with open(REG_PATH, encoding="utf-8") as f:
                raw = json.load(f)
            by_id = {b["id"]: b for b in raw["biomarkers"]}
            alias: dict[str, str] = {}
            # ids and names first (highest priority), then abbreviations, then aliases
            for b in raw["biomarkers"]:
                alias.setdefault(_norm(b["id"]), b["id"])
            for b in raw["biomarkers"]:
                alias.setdefault(_norm(b["name"]), b["id"])
                # name without parenthetical, e.g. "Urea (serum)" -> "urea"
                alias.setdefault(_norm(re.sub(r"\(.*?\)", "", b["name"])), b["id"])
            for b in raw["biomarkers"]:
                for a in b.get("abbreviations", []) or []:
                    alias.setdefault(_norm(a), b["id"])
            for b in raw["biomarkers"]:
                for a in b.get("aliases", []) or []:
                    if "not identical" in a.lower():
                        continue  # e.g. "BUN (related, not identical)" must not map
                    alias.setdefault(_norm(a), b["id"])
            alias.pop("", None)
            _cache = {"raw": raw, "by_id": by_id, "alias": alias}
        return _cache


def all_biomarkers() -> list[dict]:
    return _load()["raw"]["biomarkers"]


def registry_version() -> str:
    return _load()["raw"].get("version", "unknown")


def get_biomarker(bid: str) -> dict | None:
    return _load()["by_id"].get(bid) if bid else None


def resolve_alias(name: str | None) -> str | None:
    if not name:
        return None
    return _load()["alias"].get(_norm(name))


def canonical_unit(bid: str) -> str | None:
    b = get_biomarker(bid)
    return (b or {}).get("units", {}).get("canonical") or None


def _graph(bid: str) -> dict[str, list[tuple[str, str, float]]]:
    """unit -> [(other_unit, op, factor)] edges (both directions) from registry conversions only."""
    b = get_biomarker(bid) or {}
    conv = b.get("units", {}).get("conversions", {}) or {}
    g: dict[str, list] = {}
    for target, c in conv.items():
        src = c.get("from") or b["units"].get("canonical")
        f = float(c["factor"])
        op = c.get("op", "multiply")
        inv = "divide" if op == "multiply" else "multiply"
        g.setdefault(norm_unit(src), []).append((norm_unit(target), op, f))
        g.setdefault(norm_unit(target), []).append((norm_unit(src), inv, f))
    return g


def convert_units(bid: str, value: float, from_unit: str | None, to_unit: str | None) -> float | None:
    if value is None:
        return None
    fu, tu = norm_unit(from_unit), norm_unit(to_unit)
    if fu == tu:
        return float(value)
    g = _graph(bid)
    # BFS (graphs are tiny)
    frontier = [(fu, float(value))]
    seen = {fu}
    while frontier:
        u, v = frontier.pop(0)
        for (nu, op, f) in g.get(u, []):
            if nu in seen:
                continue
            nv = v * f if op == "multiply" else v / f
            if nu == tu:
                return nv
            seen.add(nu)
            frontier.append((nu, nv))
    return None


def convert(bid: str, value: float, from_unit: str | None) -> tuple[float, str] | None:
    """Convert to the registry canonical unit. None if unknown unit / no registry conversion.
    An empty from_unit is accepted only if the biomarker's canonical unit is also empty."""
    cu = canonical_unit(bid)
    b = get_biomarker(bid)
    if b is None or value is None:
        return None
    if not from_unit:
        return (float(value), cu or "") if not cu else None
    if cu is None:
        return None
    v = convert_units(bid, value, from_unit, cu)
    return (round(v, 6), cu) if v is not None else None


def reference_range(bid: str, age=None, sex: str | None = None) -> dict | None:
    """Most specific registry range for age/sex (sex-specific preferred over 'all').
    If sex is unknown and only sex-specific ranges exist, returns None (never guesses)."""
    b = get_biomarker(bid)
    if not b:
        return None
    best, best_score = None, -1
    for r in b.get("reference_ranges", []) or []:
        if r.get("low") is None and r.get("high") is None:
            continue
        rs = (r.get("sex") or "all").lower()
        if rs not in ("all", "any", "both"):
            if not sex or rs != sex.lower():
                continue
        if age is not None:
            amin, amax = r.get("age_min"), r.get("age_max")
            if (amin is not None and age < amin) or (amax is not None and age > amax):
                continue
        score = (2 if rs not in ("all", "any", "both") else 1)
        if r.get("note"):
            score -= 0.5  # notes often qualify context (phase, fasting...)
        if score > best_score:
            best, best_score = r, score
    return best
