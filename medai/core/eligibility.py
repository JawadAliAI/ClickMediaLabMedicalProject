"""Eligibility: which assessments can run on a patient's CONFIRMED data."""
from __future__ import annotations

import json
import threading
from pathlib import Path

from . import registry, store

CFG_DIR = Path(__file__).resolve().parent.parent / "config"
_lock = threading.Lock()
_cfg: dict | None = None


def config() -> dict:
    global _cfg
    with _lock:
        if _cfg is None:
            with open(CFG_DIR / "assessments.json", encoding="utf-8") as f:
                _cfg = json.load(f)
            _cfg["_by_id"] = {a["id"]: a for a in _cfg["assessments"]}
        return _cfg


def classification() -> dict:
    with open(CFG_DIR / "classification.json", encoding="utf-8") as f:
        return json.load(f)


def list_assessments() -> list[dict]:
    return config()["assessments"]


def get_assessment(aid: str) -> dict | None:
    return config()["_by_id"].get(aid)


def _general(profile: dict, key: str):
    v = (profile or {}).get(key)
    return v if v not in ("", None) else None


def value_in_unit(bid: str, obs: dict, unit: str | None):
    """Observation value expressed in `unit` using registry conversions only (None if impossible)."""
    if obs.get("canonical_value") is not None and obs.get("canonical_unit") is not None:
        if unit is None:
            return obs["canonical_value"]
        v = registry.convert_units(bid, obs["canonical_value"], obs["canonical_unit"], unit)
        if v is not None:
            return v
    if obs.get("value") is not None and obs.get("unit"):
        return registry.convert_units(bid, obs["value"], obs["unit"], unit or registry.canonical_unit(bid))
    return None


def _validate_marker(bid: str, obs: dict, needs_numeric: bool, unit: str | None) -> str | None:
    if obs.get("value") is None and obs.get("canonical_value") is None:
        if needs_numeric or not obs.get("value_text"):
            return "no numeric value"
        return None
    cv = obs.get("canonical_value")
    if cv is None and needs_numeric:
        return f"unit '{obs.get('unit')}' cannot be converted with registry conversions"
    bounds = config()["plausibility_bounds_canonical"].get(bid)
    if bounds and cv is not None and not (bounds[0] <= cv <= bounds[1]):
        return (f"value {cv} {obs.get('canonical_unit')} is outside plausibility bounds "
                f"[{bounds[0]}, {bounds[1]}]. This is likely a unit or entry error.")
    if cv is not None and cv < 0:
        return "negative value"
    if needs_numeric and unit and value_in_unit(bid, obs, unit) is None:
        return f"cannot convert to required unit {unit}"
    return None


def check(pid_or_obsmap, assessment_id: str, profile: dict | None = None, extracted: dict | None = None) -> dict:
    a = get_assessment(assessment_id)
    out = {"assessment_id": assessment_id, "can_run": False, "missing_required": [], "invalid": [], "available": [],
           "optional_available": [], "needs_confirmation": [], "reason": ""}
    if a is None:
        out["reason"] = "unknown assessment"
        return out
    if isinstance(pid_or_obsmap, str):
        obsmap = store.latest_observation_map(pid_or_obsmap)
        profile = store.get_profile(pid_or_obsmap) if profile is None else profile
        extracted = store.extracted_observation_map(pid_or_obsmap) if extracted is None else extracted
    else:
        obsmap = dict(pid_or_obsmap or {})
    profile = profile or {}
    extracted = extracted or {}
    if a["output_type"] == "unsupported" or a["engine"]["type"] == "unsupported":
        out["reason"] = "unsupported: " + a.get("description", "")
        return out
    numeric = a["output_type"] != "lab_panel"

    # general inputs
    for g in a.get("general_inputs", []):
        if a["output_type"] == "lab_panel":
            continue  # panels use age/sex only to pick reference ranges
        v = _general(profile, g)
        if v is None:
            out["missing_required"].append(g)
            continue
        rng = a.get("validation", {}).get(g)
        if rng and not (rng[0] <= float(v) <= rng[1]):
            out["invalid"].append({"biomarker_id": g, "reason": f"{g}={v} is outside the eligible range [{rng[0]}, {rng[1]}]"})
        else:
            out["available"].append(g)

    def consider(bid, kind):
        obs = obsmap.get(bid)
        if obs is None:
            if bid in extracted:
                out["needs_confirmation"].append({"biomarker_id": bid, "observation_id": extracted[bid]["id"]})
            return False
        err = _validate_marker(bid, obs, numeric, a.get("units", {}).get(bid))
        if err:
            out["invalid"].append({"biomarker_id": bid, "observation_id": obs.get("id"), "reason": err})
            return False
        out["optional_available" if kind == "optional" else "available"].append(bid)
        return True

    for bid in a.get("required", []):
        if not consider(bid, "required") and bid not in [i["biomarker_id"] for i in out["invalid"]]:
            out["missing_required"].append(bid)
    need = a.get("min_available", 1)
    for grp in a.get("alternatives", []):
        n = sum(1 for b in grp if consider(b, "alt"))
        if n < need:
            out["missing_required"].append("one of: " + "|".join(grp))
    for bid in a.get("optional", []):
        consider(bid, "optional")

    if out["invalid"]:
        out["reason"] = "invalid inputs: " + "; ".join(f"{i['biomarker_id']}: {i['reason']}" for i in out["invalid"])
    elif out["missing_required"]:
        out["reason"] = "missing required inputs: " + ", ".join(out["missing_required"])
        if out["needs_confirmation"]:
            out["reason"] += " (some are extracted and awaiting your confirmation)"
    else:
        out["can_run"] = True
        out["reason"] = "all required inputs are present and confirmed"
    return out


def available_assessments(pid: str) -> list[dict]:
    obsmap = store.latest_observation_map(pid)
    profile = store.get_profile(pid)
    extracted = store.extracted_observation_map(pid)
    res = []
    for a in list_assessments():
        c = check(obsmap, a["id"], profile=profile, extracted=extracted)
        if a["output_type"] == "unsupported":
            status = "unsupported"
        elif c["can_run"]:
            status = "available"
        elif c["needs_confirmation"] and not c["invalid"]:
            status = "review"
        else:
            status = "partial"
        res.append({"assessment_id": a["id"], "name": a["name"], "specialty": a["specialty"],
                    "output_type": a["output_type"], "status": status, "missing_required": c["missing_required"],
                    "invalid": c["invalid"], "available_count": len(c["available"]) + len(c["optional_available"]),
                    "needs_confirmation": c["needs_confirmation"]})
    return res
