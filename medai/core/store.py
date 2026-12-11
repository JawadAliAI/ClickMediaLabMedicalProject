"""JSON-file patient store. All writes to medai/data/ go through here.

Layout: medai/data/patients/<pid>/{profile.json, auth.json, observations.json,
documents.json, documents/<doc_id>_<name>, assessments/<aid>.json}
Thread-safe (one lock per patient) and atomic (write tmp + os.replace).
Tokens are stored only as sha256 hashes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DATA_DIR = Path(os.getenv("MEDAI_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
PID_RE = re.compile(r"^p_[0-9a-f]{12}$")
ID_RE = re.compile(r"^[a-z]+_[0-9a-f]{6,32}$")

_locks: dict[str, threading.RLock] = {}
_locks_guard = threading.Lock()


class StoreError(Exception):
    pass


class NotFound(StoreError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _lock(pid: str) -> threading.RLock:
    with _locks_guard:
        return _locks.setdefault(pid, threading.RLock())


def valid_pid(pid: str) -> bool:
    return isinstance(pid, str) and bool(PID_RE.match(pid))


def _pdir(pid: str, must_exist: bool = True) -> Path:
    if not valid_pid(pid):
        raise NotFound("invalid patient id")
    d = DATA_DIR / "patients" / pid
    if must_exist and not d.is_dir():
        raise NotFound("patient not found")
    return d


def _read(path: Path, default: Any) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def _write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ---------------- patients / auth ----------------
def create_patient(display_name: str | None = None) -> dict:
    name = (display_name or "").strip()[:80] or "Patient"
    while True:
        pid = "p_" + secrets.token_hex(6)
        d = DATA_DIR / "patients" / pid
        if not d.exists():
            break
    token = secrets.token_urlsafe(32)
    with _lock(pid):
        d.mkdir(parents=True)
        _write(d / "auth.json", {"token_sha256": hash_token(token), "created_at": _now()})
        _write(d / "profile.json", {"patient_id": pid, "display_name": name, "age": None, "sex": None,
                                     "height_cm": None, "weight_kg": None, "created_at": _now()})
        _write(d / "observations.json", [])
        _write(d / "documents.json", [])
    return {"patient_id": pid, "token": token}


def get_token_hash(pid: str) -> str | None:
    try:
        d = _pdir(pid)
    except NotFound:
        return None
    return _read(d / "auth.json", {}).get("token_sha256")


def patient_exists(pid: str) -> bool:
    try:
        _pdir(pid)
        return True
    except NotFound:
        return False


PROFILE_FIELDS = {"display_name", "age", "sex", "height_cm", "weight_kg"}


def get_profile(pid: str) -> dict:
    d = _pdir(pid)
    return _read(d / "profile.json", {})


def update_profile(pid: str, changes: dict) -> dict:
    d = _pdir(pid)
    with _lock(pid):
        prof = _read(d / "profile.json", {})
        for k, v in (changes or {}).items():
            if k not in PROFILE_FIELDS:
                continue
            if k == "sex" and v not in ("male", "female", None):
                raise StoreError("sex must be male|female|null")
            if k in ("age", "height_cm", "weight_kg") and v is not None:
                v = float(v)
                if v < 0 or v > {"age": 130, "height_cm": 260, "weight_kg": 400}[k]:
                    raise StoreError(f"{k} out of plausible range")
                if k == "age" and v == int(v):
                    v = int(v)
            if k == "display_name":
                v = (str(v or "").strip()[:80]) or "Patient"
            prof[k] = v
        prof["updated_at"] = _now()
        _write(d / "profile.json", prof)
        return prof


# ---------------- observations ----------------
OBS_FIELDS = ["warnings", "biomarker_id", "raw_name", "value", "value_text", "unit", "canonical_value", "canonical_unit",
              "ref_low", "ref_high", "ref_text", "ref_source", "flag", "collected_at", "source", "status"]


def _normalize_obs(pid: str, o: dict) -> dict:
    """Fill canonical value / flag from the registry when possible (never invents values)."""
    from . import registry
    obs = {k: o.get(k) for k in OBS_FIELDS}
    raw_name = obs.get("raw_name")
    src_type = (o.get("source") or {}).get("type", "manual")
    bid = obs.get("biomarker_id")
    # Only resolve raw names for manual entry (or explicit resolve=True); document rows keep
    # EXTRACT's mapping decision (e.g. ambiguous -> unmapped).
    if not bid and raw_name and (src_type == "manual" or o.get("resolve") is True):
        bid = registry.resolve_alias(raw_name)
    if bid and not registry.get_biomarker(bid):
        bid = registry.resolve_alias(bid)
    obs["biomarker_id"] = bid
    if obs.get("value") is not None:
        try:
            obs["value"] = float(obs["value"])
        except (TypeError, ValueError):
            obs["value_text"] = obs.get("value_text") or str(obs["value"])
            obs["value"] = None
    if bid and obs.get("value") is not None and obs.get("canonical_value") is None:
        conv = registry.convert(bid, obs["value"], obs.get("unit")) if (obs.get("unit") or not registry.canonical_unit(bid)) else None
        if not obs.get("unit") and registry.canonical_unit(bid):
            obs["warnings"] = list(o.get("warnings") or []) + ["no unit: value not converted; please confirm the unit"]
        if conv:
            obs["canonical_value"], obs["canonical_unit"] = conv
    src = obs.get("source") or {}
    obs["source"] = {"type": src.get("type", "manual"), "document_id": src.get("document_id"),
                     "page": src.get("page"), "raw_text": src.get("raw_text"),
                     "confidence": src.get("confidence", 1.0 if src.get("type", "manual") == "manual" else None)}
    if obs.get("ref_low") is None and obs.get("ref_high") is None and not obs.get("ref_text") and bid:
        try:
            prof = get_profile(pid)
        except NotFound:
            prof = {}
        rr = registry.reference_range(bid, prof.get("age"), prof.get("sex"))
        if rr and obs.get("canonical_value") is not None and rr.get("unit") == obs.get("canonical_unit"):
            obs["ref_low"], obs["ref_high"], obs["ref_source"] = rr.get("low"), rr.get("high"), "registry"
    elif obs.get("ref_source") is None and (obs.get("ref_low") is not None or obs.get("ref_high") is not None):
        obs["ref_source"] = "report"
    if not obs.get("flag"):
        obs["flag"] = _flag(obs)
    if obs.get("status") not in ("extracted", "confirmed", "rejected"):
        obs["status"] = "confirmed" if obs["source"]["type"] == "manual" else "extracted"
    return obs


def _flag(obs: dict) -> str:
    lo, hi = obs.get("ref_low"), obs.get("ref_high")
    # compare in the unit the range is expressed in
    v = obs.get("canonical_value") if obs.get("ref_source") == "registry" else obs.get("value")
    if v is None or (lo is None and hi is None):
        return "unknown"
    if lo is not None and v < lo:
        return "low"
    if hi is not None and v > hi:
        return "high"
    return "normal"


def get_observations(pid: str, status: str | None = None) -> list[dict]:
    d = _pdir(pid)
    obs = _read(d / "observations.json", [])
    return [o for o in obs if status is None or o.get("status") == status]


def add_observations(pid: str, items: list[dict]) -> list[dict]:
    """Append observations. Never overwrites; if a confirmed observation exists for the same
    biomarker + collected_at, the new one records `supersedes` pointing at it."""
    d = _pdir(pid)
    out = []
    with _lock(pid):
        obs = _read(d / "observations.json", [])
        for it in items or []:
            n = _normalize_obs(pid, it)
            n["id"] = "obs_" + secrets.token_hex(8)
            n["patient_id"] = pid
            n["created_at"] = _now()
            n["supersedes"] = None
            if n["biomarker_id"]:
                prev = [o for o in obs if o.get("biomarker_id") == n["biomarker_id"] and o.get("status") == "confirmed"
                        and o.get("collected_at") == n.get("collected_at")]
                if prev:
                    n["supersedes"] = prev[-1]["id"]
            obs.append(n)
            out.append(n)
        _write(d / "observations.json", obs)
    return out


def confirm_observations(pid: str, ids: list[str], corrections: dict | None = None) -> list[dict]:
    d = _pdir(pid)
    corrections = corrections or {}
    ids = set(ids or []) | set(corrections.keys())
    out = []
    with _lock(pid):
        obs = _read(d / "observations.json", [])
        for o in obs:
            if o["id"] not in ids:
                continue
            c = corrections.get(o["id"]) or {}
            if c.get("status") == "rejected" or c.get("reject"):
                o["status"] = "rejected"
            else:
                if c:
                    merged = {**o, **{k: v for k, v in c.items() if k in OBS_FIELDS}}
                    if any(k in c for k in ("value", "unit", "biomarker_id")):
                        merged["canonical_value"] = None
                        merged["canonical_unit"] = None
                        merged["flag"] = None
                        if not any(k in c for k in ("ref_low", "ref_high")) and o.get("ref_source") == "registry":
                            merged["ref_low"] = merged["ref_high"] = merged["ref_source"] = None
                    n = _normalize_obs(pid, merged)
                    o.update(n)
                    o["corrected"] = True
                o["status"] = "confirmed"
            o["confirmed_at"] = _now()
            out.append(o)
        _write(d / "observations.json", obs)
    return out


def latest_observation_map(pid: str) -> dict[str, dict]:
    """Confirmed observations only; newest collected_at (then created_at) per biomarker."""
    best: dict[str, dict] = {}
    for o in get_observations(pid, status="confirmed"):
        b = o.get("biomarker_id")
        if not b:
            continue
        key = (o.get("collected_at") or "", o.get("created_at") or "")
        cur = best.get(b)
        if cur is None or key >= (cur.get("collected_at") or "", cur.get("created_at") or ""):
            best[b] = o
    return best


def extracted_observation_map(pid: str) -> dict[str, dict]:
    best: dict[str, dict] = {}
    for o in get_observations(pid, status="extracted"):
        if o.get("biomarker_id"):
            best[o["biomarker_id"]] = o
    return best


# ---------------- documents ----------------
_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def save_document(pid: str, filename: str, data: bytes, meta: dict | None = None) -> str:
    d = _pdir(pid)
    doc_id = "doc_" + secrets.token_hex(8)
    safe = _SAFE_NAME.sub("_", os.path.basename(filename or "upload"))[:100] or "upload"
    with _lock(pid):
        (d / "documents").mkdir(exist_ok=True)
        path = d / "documents" / f"{doc_id}_{safe}"
        with open(path, "wb") as f:
            f.write(data)
        docs = _read(d / "documents.json", [])
        docs.append({"document_id": doc_id, "filename": safe, "size": len(data), "uploaded_at": _now(),
                     "stored_as": path.name, "meta": meta or {}})
        _write(d / "documents.json", docs)
    return doc_id


def list_documents(pid: str) -> list[dict]:
    d = _pdir(pid)
    return _read(d / "documents.json", [])


def document_path(pid: str, document_id: str) -> Path | None:
    for doc in list_documents(pid):
        if doc["document_id"] == document_id:
            return _pdir(pid) / "documents" / doc["stored_as"]
    return None


def update_document_meta(pid: str, document_id: str, meta: dict) -> None:
    d = _pdir(pid)
    with _lock(pid):
        docs = _read(d / "documents.json", [])
        for doc in docs:
            if doc["document_id"] == document_id:
                doc["meta"] = {**doc.get("meta", {}), **(meta or {})}
        _write(d / "documents.json", docs)


# ---------------- assessments ----------------
def save_assessment(pid: str, snapshot: dict) -> str:
    d = _pdir(pid)
    aid = snapshot.get("id") or ("asr_" + secrets.token_hex(8))
    if not ID_RE.match(aid):
        raise StoreError("invalid assessment id")
    snapshot = {**snapshot, "id": aid, "patient_id": pid}
    snapshot.setdefault("created_at", _now())
    with _lock(pid):
        _write(d / "assessments" / f"{aid}.json", snapshot)
    return aid


def list_assessments(pid: str) -> list[dict]:
    d = _pdir(pid) / "assessments"
    if not d.is_dir():
        return []
    items = [_read(p, None) for p in d.glob("asr_*.json")]
    items = [i for i in items if i]
    items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return items


def get_assessment(pid: str, aid: str) -> dict | None:
    if not isinstance(aid, str) or not ID_RE.match(aid):
        return None
    return _read(_pdir(pid) / "assessments" / f"{aid}.json", None)
