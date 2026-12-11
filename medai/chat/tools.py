"""Read-only, patient-scoped chat tools.

The patient id is bound by the server from the authorized request path; tool schemas have no
patient argument and any patient-like argument the model sends is discarded.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

from . import retrieval

ROOT = Path(__file__).resolve().parents[2]
BIO_REG = ROOT / "medai" / "registry" / "BIOMARKER_REGISTRY.json"
MODEL_REG = ROOT / "medai" / "models" / "MODEL_REGISTRY.json"
CFG = ROOT / "medai" / "config"
FORBIDDEN_ARGS = {"patient_id", "pid", "patient", "user_id", "token"}


# ---------- data access helpers (CORE modules preferred, JSON fallback) ----------
def _store():
    from medai.core import store
    return store


@lru_cache(maxsize=1)
def _biomarkers() -> dict[str, dict]:
    d = json.loads(BIO_REG.read_text(encoding="utf-8"))
    return {b["id"]: b for b in d["biomarkers"]}


def _get_biomarker(bid: str) -> dict | None:
    try:
        from medai.core import registry
        b = registry.get_biomarker(bid)
        if b:
            return b
    except Exception:
        pass
    return _biomarkers().get(bid)


def _resolve(name: str) -> str | None:
    if not name:
        return None
    if name in _biomarkers():
        return name
    try:
        from medai.core import registry
        r = registry.resolve_alias(name)
        if r:
            return r
    except Exception:
        pass
    key = "".join(c for c in name.lower() if c.isalnum())
    for b in _biomarkers().values():
        for n in [b["id"], b["name"], *(b.get("aliases") or []), *(b.get("abbreviations") or [])]:
            if "".join(c for c in str(n).lower() if c.isalnum()) == key:
                return b["id"]
    return None


def _json_cfg(name: str, default):
    p = CFG / name
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def _assessments() -> list[dict]:
    d = _json_cfg("assessments.json", [])
    return d.get("assessments", []) if isinstance(d, dict) else d


def _obs_view(o: dict) -> dict:
    keys = ["id", "biomarker_id", "raw_name", "value", "value_text", "unit", "canonical_value", "canonical_unit",
            "ref_low", "ref_high", "ref_text", "ref_source", "flag", "collected_at", "status"]
    v = {k: o.get(k) for k in keys}
    v["source_type"] = (o.get("source") or {}).get("type")
    return v


# ---------- tools ----------
def list_medical_specialties(pid: str) -> dict:
    cls = _json_cfg("classification.json", None)
    if cls:
        specs = cls.get("specialties", cls) if isinstance(cls, dict) else cls
        out = [{"id": s.get("id"), "name": s.get("name")} for s in specs] if isinstance(specs, list) else specs
        return {"ok": True, "data": out, "source": "medai/config/classification.json"}
    names = sorted({s for b in _biomarkers().values() for s in b.get("specialties") or []})
    return {"ok": True, "data": names, "source": "registry"}


def list_disease_categories(pid: str, specialty: str | None = None) -> dict:
    cls = _json_cfg("classification.json", None)
    if cls:
        specs = cls.get("specialties", []) if isinstance(cls, dict) else cls
        if specialty:
            specs = [s for s in specs if specialty.lower() in (str(s.get("id")) + " " + str(s.get("name"))).lower()]
        return {"ok": True, "data": specs, "source": "medai/config/classification.json"}
    out: dict[str, set] = {}
    for b in _biomarkers().values():
        for s in b.get("specialties") or []:
            if specialty and specialty.lower() not in s.lower():
                continue
            out.setdefault(s, set()).update(b.get("conditions") or [])
    return {"ok": True, "data": {k: sorted(v) for k, v in out.items()}, "source": "registry"}


def get_assessment_requirements(pid: str, assessment_id: str) -> dict:
    for a in _assessments():
        if a.get("id") == assessment_id:
            keys = ["id", "name", "specialty", "condition", "description", "general_inputs", "required", "optional",
                    "alternatives", "units", "engine", "output_type", "eligibility", "limitations", "clinical_review_status"]
            return {"ok": True, "data": {k: a.get(k) for k in keys}, "source": "assessment:" + assessment_id}
    return {"ok": False, "error": f"unknown assessment '{assessment_id}'",
            "data": {"known": [a.get("id") for a in _assessments()]}}


def get_patient_biomarkers(pid: str, biomarker_ids: list[str] | None = None, include_unconfirmed: bool = False) -> dict:
    st = _store()
    latest = st.latest_observation_map(pid)
    ids = [(_resolve(b) or b) for b in biomarker_ids] if biomarker_ids else None
    conf = [_obs_view(o) for k, o in latest.items() if ids is None or k in ids]
    data = {"confirmed_latest": conf}
    if include_unconfirmed:
        data["unconfirmed_extracted"] = [_obs_view(o) for o in st.get_observations(pid, status="extracted")
                                         if ids is None or o.get("biomarker_id") in ids]
    if ids:
        data["not_found"] = [i for i in ids if i not in latest]
    return {"ok": True, "data": data, "source": "observations"}


def get_department_biomarkers(pid: str, specialty: str) -> dict:
    latest = _store().latest_observation_map(pid)
    rows = []
    for b in _biomarkers().values():
        if any(specialty.lower() in s.lower() for s in b.get("specialties") or []):
            o = latest.get(b["id"])
            rows.append({"biomarker_id": b["id"], "name": b["name"], "patient_value": _obs_view(o) if o else None})
    return {"ok": True, "data": {"specialty": specialty, "biomarkers": rows,
                                 "measured": sum(1 for r in rows if r["patient_value"]),
                                 "not_measured": [r["biomarker_id"] for r in rows if not r["patient_value"]]},
            "source": "registry+observations"}


def get_uploaded_reports(pid: str) -> dict:
    docs = _store().list_documents(pid)
    safe = [{k: v for k, v in d.items() if k not in ("path", "stored_path", "file_path")} for d in docs]
    return {"ok": True, "data": safe, "source": "documents"}


def get_missing_biomarkers(pid: str, assessment_id: str) -> dict:
    from medai.core import eligibility
    return {"ok": True, "data": eligibility.check(pid, assessment_id), "source": "eligibility:" + assessment_id}


def get_available_assessments(pid: str) -> dict:
    from medai.core import eligibility
    return {"ok": True, "data": eligibility.available_assessments(pid), "source": "eligibility"}


def get_prediction_result(pid: str, assessment_id: str | None = None, latest: bool = True) -> dict:
    items = _store().list_assessments(pid)
    if assessment_id:
        items = [a for a in items if a.get("assessment_id") == assessment_id]
    items = sorted(items, key=lambda a: a.get("created_at") or "", reverse=True)
    if latest:
        items = items[:1]
    if not items:
        return {"ok": True, "data": None, "note": "no saved assessment result; none must be assumed", "source": "assessments"}
    return {"ok": True, "data": items, "source": "assessments"}


def get_biomarker_history(pid: str, biomarker_id: str) -> dict:
    bid = _resolve(biomarker_id) or biomarker_id
    obs = [o for o in _store().get_observations(pid, status="confirmed") if o.get("biomarker_id") == bid]
    obs.sort(key=lambda o: (o.get("collected_at") or "", o.get("created_at") or ""))
    return {"ok": True, "data": {"biomarker_id": bid, "series": [_obs_view(o) for o in obs]}, "source": "observations"}


def compare_medical_reports(pid: str, date_a: str | None = None, date_b: str | None = None,
                            biomarker_ids: list[str] | None = None) -> dict:
    obs = [o for o in _store().get_observations(pid, status="confirmed") if o.get("collected_at")]
    ids = {(_resolve(b) or b) for b in biomarker_ids} if biomarker_ids else None
    by_date: dict[str, dict[str, dict]] = {}
    for o in sorted(obs, key=lambda o: o.get("created_at") or ""):
        if ids is None or o.get("biomarker_id") in ids:
            by_date.setdefault(o["collected_at"], {})[o["biomarker_id"]] = o
    dates = sorted(by_date)
    if not (date_a and date_b):
        if len(dates) < 2:
            return {"ok": False, "error": "need confirmed results from at least two collection dates", "data": {"dates": dates}}
        date_a, date_b = dates[-2], dates[-1]
    a, b = by_date.get(date_a, {}), by_date.get(date_b, {})
    rows = []
    for bid in sorted(set(a) | set(b)):
        oa, ob = a.get(bid), b.get(bid)
        row = {"biomarker_id": bid, "a": _obs_view(oa) if oa else None, "b": _obs_view(ob) if ob else None}
        if oa and ob:
            va, vb = oa.get("canonical_value"), ob.get("canonical_value")
            ua, ub = oa.get("canonical_unit"), ob.get("canonical_unit")
            if va is None or vb is None or ua != ub:
                va, vb, ua, ub = oa.get("value"), ob.get("value"), oa.get("unit"), ob.get("unit")
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and ua == ub:
                row["delta"] = round(vb - va, 4)
                row["unit"] = ua
                row["pct_change"] = round((vb - va) / va * 100, 2) if va else None
            else:
                row["delta"] = None
                row["note"] = "not numerically comparable (unit mismatch or text value)"
            row["flag_change"] = f"{oa.get('flag')} -> {ob.get('flag')}"
        rows.append(row)
    return {"ok": True, "data": {"date_a": date_a, "date_b": date_b, "available_dates": dates, "rows": rows},
            "source": "observations"}


def explain_biomarker(pid: str, biomarker: str) -> dict:
    bid = _resolve(biomarker)
    b = _get_biomarker(bid) if bid else None
    if not b:
        return {"ok": False, "error": f"biomarker '{biomarker}' not in registry"}
    data = {"id": b["id"], "name": b.get("name"), "aliases": b.get("aliases"), "abbreviations": b.get("abbreviations"),
            "canonical_unit": (b.get("units") or {}).get("canonical"), "registry_reference_ranges": b.get("reference_ranges"),
            "specialties": b.get("specialties"), "associated_conditions": b.get("conditions"),
            "models_using_it": b.get("models"), "flags": b.get("flags")}
    try:
        from medai.core import registry
        prof = _store().get_profile(pid)
        data["range_for_patient_profile"] = registry.reference_range(b["id"], prof.get("age"), prof.get("sex"))
    except Exception:
        pass
    if "Oncology" in (b.get("specialties") or []):
        data["policy"] = "tumour marker: descriptive only, cannot confirm or exclude cancer"
    data["knowledge"] = [{k: c[k] for k in ("doc_id", "section")} for c in retrieval.search(b["name"], k=2, biomarker_id=b["id"], use_embeddings=False)]
    return {"ok": True, "data": data, "source": "registry:" + b["id"]}


def search_medical_knowledge(pid: str, query: str, k: int = 4, specialty: str | None = None, biomarker: str | None = None) -> dict:
    hits = retrieval.search(query, k=k, specialty=specialty, biomarker_id=_resolve(biomarker) if biomarker else None)
    return {"ok": True, "data": hits, "citations": [[h["doc_id"], h["section"]] for h in hits], "source": "knowledge"}


def get_model_limitations(pid: str, model_id: str | None = None) -> dict:
    models = json.loads(MODEL_REG.read_text(encoding="utf-8"))
    keys = ["id", "name", "type", "target", "validation_status", "limitations", "unsupported_uses", "population"]
    sel = [{k: m.get(k) for k in keys} for m in models if not model_id or model_id in m["id"]]
    return {"ok": True, "data": sel or [{k: m.get(k) for k in keys} for m in models], "source": "MODEL_REGISTRY.json"}


# ---------- schemas + dispatcher ----------
def _fn(name, desc, props=None, required=None):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props or {}, "required": required or [], "additionalProperties": False}}}


_S = {"type": "string"}
_SL = {"type": "array", "items": {"type": "string"}}
TOOL_SCHEMAS = [
    _fn("list_medical_specialties", "List medical specialties covered by the platform."),
    _fn("list_disease_categories", "List condition/disease categories, optionally for one specialty.", {"specialty": _S}),
    _fn("get_assessment_requirements", "Required/optional biomarkers, units, engine and limitations of an assessment.", {"assessment_id": _S}, ["assessment_id"]),
    _fn("get_patient_biomarkers", "The current patient's latest confirmed lab results (optionally also unconfirmed extracted ones).",
        {"biomarker_ids": _SL, "include_unconfirmed": {"type": "boolean"}}),
    _fn("get_department_biomarkers", "Biomarkers of a specialty with the current patient's values where measured.", {"specialty": _S}, ["specialty"]),
    _fn("get_uploaded_reports", "List documents the current patient uploaded."),
    _fn("get_missing_biomarkers", "Eligibility check: which required biomarkers the patient is missing for an assessment.", {"assessment_id": _S}, ["assessment_id"]),
    _fn("get_available_assessments", "Assessments and whether the current patient can run them."),
    _fn("get_prediction_result", "Saved assessment results (model/formula outputs) for the current patient.", {"assessment_id": _S, "latest": {"type": "boolean"}}),
    _fn("get_biomarker_history", "Time series of one biomarker for the current patient, by collection date.", {"biomarker_id": _S}, ["biomarker_id"]),
    _fn("compare_medical_reports", "Compare confirmed results between two collection dates (YYYY-MM-DD); defaults to the two latest.",
        {"date_a": _S, "date_b": _S, "biomarker_ids": _SL}),
    _fn("explain_biomarker", "Registry definition of a biomarker: name, unit, reference ranges, associations.", {"biomarker": _S}, ["biomarker"]),
    _fn("search_medical_knowledge", "Search the curated platform knowledge base; returns citations [doc_id, section].",
        {"query": _S, "k": {"type": "integer"}, "specialty": _S, "biomarker": _S}, ["query"]),
    _fn("get_model_limitations", "Model cards: validation status, limitations, unsupported uses.", {"model_id": _S}),
]

TOOLS: dict[str, Callable[..., dict]] = {f.__name__: f for f in [
    list_medical_specialties, list_disease_categories, get_assessment_requirements, get_patient_biomarkers,
    get_department_biomarkers, get_uploaded_reports, get_missing_biomarkers, get_available_assessments,
    get_prediction_result, get_biomarker_history, compare_medical_reports, explain_biomarker,
    search_medical_knowledge, get_model_limitations]}


def dispatch(name: str, args: dict | str | None, pid: str) -> dict:
    """Execute a tool. `pid` comes only from the authorized request; model args cannot override it."""
    fn = TOOLS.get(name)
    if fn is None:
        return {"ok": False, "error": f"unknown tool {name}"}
    if isinstance(args, str):
        try:
            args = json.loads(args or "{}")
        except Exception:
            return {"ok": False, "error": "invalid JSON arguments"}
    args = {k: v for k, v in (args or {}).items() if k not in FORBIDDEN_ARGS}
    allowed = set(next(s for s in TOOL_SCHEMAS if s["function"]["name"] == name)["function"]["parameters"]["properties"])
    args = {k: v for k, v in args.items() if k in allowed}
    try:
        return fn(pid, **args)
    except Exception as e:  # tool errors are reported to the model, never crash the turn
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
