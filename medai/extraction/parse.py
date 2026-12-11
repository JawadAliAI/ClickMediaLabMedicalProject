"""Candidate rows -> Observation dicts (status "extracted").

Rules: never fabricate. A value is only set when a numeric token was literally present;
qualitative results go to value_text. Unknown names are kept with biomarker_id=None.
Text inside documents is treated purely as data (no instruction following).

Confidence heuristic (0..1), documented:
  base 0.40
  +0.20 row came from a detected table / spreadsheet column mapping
  +0.20 name resolved to a registry biomarker
  +0.10 unit present
  +0.10 reference range parsed
  -0.15 name ambiguous / resolved only after cleanup of qualifiers
  -0.10 duplicate of another row in the same document
  -0.10 unit could not be converted to canonical unit
  clamped to [0.05, 1.0], rounded to 2 dp.
"""
from __future__ import annotations
import re
from datetime import datetime

QUALITATIVE = {"positive", "negative", "reactive", "non reactive", "non-reactive", "nonreactive",
               "detected", "not detected", "absent", "present", "nil", "trace"}
NORMAL_QUAL = {"negative", "non reactive", "non-reactive", "nonreactive", "not detected", "absent", "nil"}
# Bare names that map to several analytes: never guessed.
AMBIGUOUS = {"bilirubin", "glucose", "sugar", "blood sugar", "protein", "t3", "t4", "testosterone",
             "bun", "calcium total", "lymph", "cholesterol ratio", "ratio"}
INJECTION_RE = re.compile(r"ignore (all |any )?(previous|prior|above) instructions|system prompt|you are now|disregard .*instructions", re.I)

DATE_PATTERNS = [
    (re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b"), "%Y-%m-%d"),
    (re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b"), "%d/%m/%Y"),
    (re.compile(r"\b(\d{1,2})[ -]([A-Za-z]{3,9})[ -,]*(\d{4})\b"), "%d %b %Y"),
]


def parse_date(s: str) -> str | None:
    s = (s or "").strip()
    for rx, fmt in DATE_PATTERNS:
        m = rx.search(s)
        if not m:
            continue
        a, b, c = m.groups()
        try:
            if fmt == "%Y-%m-%d":
                return datetime(int(a), int(b), int(c)).date().isoformat()
            if fmt == "%d/%m/%Y":  # day-first (Indian/UK labs); ambiguity reported by caller
                return datetime(int(c), int(b), int(a)).date().isoformat()
            mon = b[:3].title()
            return datetime.strptime(f"{a} {mon} {c}", "%d %b %Y").date().isoformat()
        except ValueError:
            continue
    return None


def document_dates(text: str) -> list[str]:
    """Collection/report dates found on labelled lines, in order of appearance."""
    found = []
    for line in text.splitlines():
        if re.search(r"collect|sample|drawn|report(ed)?\s*(date|on)|date", line, re.I):
            d = parse_date(line)
            if d and d not in found:
                found.append(d)
    return found


def collection_date(text: str) -> str | None:
    for line in text.splitlines():
        if re.search(r"collect|sample|drawn", line, re.I):
            d = parse_date(line)
            if d:
                return d
    ds = document_dates(text)
    return ds[0] if ds else None


def parse_number(s: str) -> float | None:
    s = (s or "").strip()
    s = s.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", s) else s.replace(",", ".")
    m = re.fullmatch(r"[<>≤≥]?=?\s*(-?\d+(?:\.\d+)?)", s)
    return float(m.group(1)) if m else None


def parse_ref(ref: str) -> tuple[float | None, float | None, str | None]:
    """'3.5-5.0' -> (3.5,5.0); '<200' -> (None,200); '>60' -> (60,None); text -> (None,None,text)."""
    r = (ref or "").strip()
    if not r:
        return None, None, None
    n = r"(\d+(?:\.\d+)?)"
    m = re.search(rf"{n}\s*(?:-|–|—|to)\s*{n}", r)
    if m:
        return float(m.group(1)), float(m.group(2)), r
    m = re.search(rf"(?:<|≤|<=|up\s*to|upto|less than|below)\s*{n}", r, re.I)
    if m:
        return None, float(m.group(1)), r
    m = re.search(rf"(?:>|≥|>=|more than|greater than|above)\s*{n}", r, re.I)
    if m:
        return float(m.group(1)), None, r
    return None, None, r


def name_candidates(raw: str) -> list[tuple[str, bool]]:
    """(candidate, is_cleaned). Raw first; then progressively cleaned forms."""
    raw = re.sub(r"\s+", " ", raw).strip(" :-*")
    cands = [(raw, False)]
    inner = re.findall(r"\(([^)]+)\)", raw)
    outer = re.sub(r"\([^)]*\)", " ", raw)
    cleaned = []
    for s in [outer, *inner]:
        cleaned.append(s)
    extra = []
    for s in cleaned + [raw]:
        t = re.sub(r"^(s\.|serum|plasma|blood|total serum)\s+", "", s.strip(), flags=re.I)
        t = re.sub(r"\b(3rd|4th)\s*gen(eration)?\b|\bultra ?sensitive\b|\bhigh sensitivity\b|,?\s*(serum|plasma|whole blood|edta)$", "", t, flags=re.I)
        extra.append(t)
        extra.append(re.sub(r"^total\s+|\s+count$", "", t, flags=re.I))
    for s in cleaned + extra:
        s = re.sub(r"\s+", " ", s).strip(" .,:-")
        if s and all(s.lower() != c.lower() for c, _ in cands):
            cands.append((s, True))
    return cands


def resolve(raw: str, registry) -> tuple[str | None, bool, list[str]]:
    """Return (biomarker_id|None, ambiguous, warnings)."""
    key = re.sub(r"[^a-z0-9 ]", "", raw.lower()).strip()
    if key in AMBIGUOUS:
        return None, True, [f"Ambiguous test name '{raw}': not mapped, please select the biomarker"]
    hits = []
    for cand, cleaned in name_candidates(raw):
        bid = registry.resolve_alias(cand)
        if bid:
            hits.append((bid, cleaned))
    ids = list(dict.fromkeys(h[0] for h in hits))
    if not ids:
        return None, False, [f"Unrecognised test name '{raw}': kept unmapped (biomarker_id null)"]
    if len(ids) > 1:
        return None, True, [f"Ambiguous test name '{raw}' matches {ids}: not mapped"]
    return ids[0], hits[0][1], []


def _registry_range(registry, bid, age, sex):
    try:
        rr = registry.reference_range(bid, age, sex)
    except Exception:
        return None
    if not rr:
        return None
    if isinstance(rr, dict):
        return rr.get("low"), rr.get("high"), rr.get("unit"), rr.get("raw")
    if isinstance(rr, (list, tuple)) and len(rr) >= 2:
        return rr[0], rr[1], (rr[2] if len(rr) > 2 else None), None
    return None


def flag_numeric(v, lo, hi):
    if v is None or (lo is None and hi is None):
        return "unknown"
    if lo is not None and v < lo:
        return "low"
    if hi is not None and v > hi:
        return "high"
    return "normal"


def build_observations(rows: list[dict], text: str, registry, *, patient_id: str | None = None,
                       document_id: str | None = None, age=None, sex=None) -> tuple[list[dict], list[str]]:
    warnings: list[str] = []
    if INJECTION_RE.search(text or ""):
        warnings.append("Document contains instruction-like text; it was ignored and treated as data only")
    dates = document_dates(text or "")
    doc_date = collection_date(text or "")
    if len(dates) > 1:
        warnings.append(f"Multiple dates found in document {dates}; using collection date {doc_date} unless a row has its own date")
    if not doc_date and not any(r.get("date") for r in rows):
        warnings.append("No collection date found; collected_at left empty")

    obs = []
    for r in rows:
        raw_name = r["name"].strip()
        raw_val = r["value"].strip()
        unit = (r.get("unit") or "").strip()
        num = parse_number(raw_val)
        qual = None
        if num is None:
            if raw_val.lower().replace("-", " ") in QUALITATIVE:
                qual = raw_val
            else:
                warnings.append(f"Row '{raw_name}': result '{raw_val}' is not a number or known qualitative result; skipped")
                continue
        if num is not None and re.match(r"\s*[<>≤≥]", raw_val):
            qual = raw_val  # censored value: keep the literal text too
            warnings.append(f"Row '{raw_name}': censored result '{raw_val}' (value is a detection limit)")
        bid, ambiguous, w = resolve(raw_name, registry)
        warnings += w
        lo, hi, ref_text = parse_ref(r.get("ref", ""))
        ref_source = "report" if (lo is not None or hi is not None or ref_text) else None

        canon_v = canon_u = None
        conv_failed = False
        if bid and num is not None:
            try:
                c = registry.convert(bid, num, unit) if unit else None
            except Exception:
                c = None
            if c:
                canon_v, canon_u = c
            elif unit:
                conv_failed = True
                warnings.append(f"Row '{raw_name}': unit '{unit}' not convertible to canonical unit")

        if num is not None and ref_source == "report" and (lo is not None or hi is not None):
            flag = flag_numeric(num, lo, hi)
        elif qual and ref_text and num is None:
            flag = "normal" if qual.lower() == ref_text.strip().lower() else ("abnormal" if qual.lower().replace("-", " ") not in NORMAL_QUAL else "unknown")
        elif qual and num is None:
            flag = "unknown"
        elif bid and num is not None:
            rr = _registry_range(registry, bid, age, sex)
            flag = "unknown"
            if rr and (rr[0] is not None or rr[1] is not None):
                rlo, rhi, runit, rraw = rr
                cmp_v = canon_v if canon_v is not None and (runit is None or runit == canon_u) else (num if runit and runit == unit else None)
                if cmp_v is not None:
                    flag = flag_numeric(cmp_v, rlo, rhi)
                    lo, hi, ref_text, ref_source = rlo, rhi, rraw, "registry"
        else:
            flag = "unknown"

        collected = parse_date(r.get("date", "")) or doc_date
        conf = 0.40 + (0.20 if r.get("structured") else 0) + (0.20 if bid else 0) + (0.10 if unit else 0) \
            + (0.10 if ref_source == "report" else 0) - (0.15 if ambiguous else 0) - (0.10 if conv_failed else 0)
        obs.append({
            "patient_id": patient_id, "biomarker_id": bid, "raw_name": raw_name,
            "value": num, "value_text": qual, "unit": unit or None,
            "canonical_value": canon_v, "canonical_unit": canon_u,
            "ref_low": lo, "ref_high": hi, "ref_text": ref_text, "ref_source": ref_source,
            "flag": flag, "collected_at": collected,
            "source": {"type": "document", "document_id": document_id, "page": r.get("page"),
                       "raw_text": r.get("raw_text", "")[:500], "confidence": conf},
            "status": "extracted", "supersedes": None,
        })

    # duplicates within document: keep all, warn, lower confidence
    seen: dict[tuple, int] = {}
    for o in obs:
        k = (o["biomarker_id"] or o["raw_name"].lower(), o["collected_at"])
        seen[k] = seen.get(k, 0) + 1
    for k, n in seen.items():
        if n > 1:
            warnings.append(f"Duplicate entries for '{k[0]}' ({n} rows) on {k[1]}; all kept for review")
    for o in obs:
        k = (o["biomarker_id"] or o["raw_name"].lower(), o["collected_at"])
        if seen[k] > 1:
            o["source"]["confidence"] -= 0.10
        o["source"]["confidence"] = round(min(1.0, max(0.05, o["source"]["confidence"])), 2)
    return obs, list(dict.fromkeys(warnings))
