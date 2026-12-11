"""Run an assessment: snapshot confirmed inputs, convert units, call model/formula/panel, save.
No LLM is involved. Every number comes from a model service, a published formula, or the patient's data."""
from __future__ import annotations

import math
import secrets
from datetime import date, datetime, timezone

import httpx

from . import eligibility, formulas, registry, store

CRP_WARNING = ("CRP unit convention unverified: the bio-age model's CRP input transform "
               "(see assessments.json model_transforms and OPEN_QUESTIONS.md Q1) may not match its training data.")


class RoutingError(Exception):
    def __init__(self, status: int, message: str, detail=None):
        super().__init__(message)
        self.status, self.message, self.detail = status, message, detail


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _snap(bid, obs, unit=None):
    v = eligibility.value_in_unit(bid, obs, unit) if unit else obs.get("canonical_value")
    return {"biomarker_id": bid, "observation_id": obs.get("id"), "value": obs.get("value"),
            "value_text": obs.get("value_text"), "unit": obs.get("unit"),
            "canonical_value": obs.get("canonical_value"), "canonical_unit": obs.get("canonical_unit"),
            "used_value": None if v is None else round(v, 6), "used_unit": unit or obs.get("canonical_unit"),
            "collected_at": obs.get("collected_at"), "source": (obs.get("source") or {}).get("type"),
            "ref_low": obs.get("ref_low"), "ref_high": obs.get("ref_high"), "ref_text": obs.get("ref_text"),
            "ref_source": obs.get("ref_source"), "flag": obs.get("flag")}


def _date_spread_warning(snaps):
    ds = []
    for s in snaps:
        try:
            ds.append(date.fromisoformat(str(s.get("collected_at"))[:10]))
        except (TypeError, ValueError):
            pass
    if len(ds) >= 2 and (max(ds) - min(ds)).days > 90:
        return f"Inputs were collected {(max(ds) - min(ds)).days} days apart. Results are most meaningful for same-draw samples."
    if len(ds) < len(snaps):
        return "Some inputs have no collection date."
    return None


def _model(a, obsmap, profile):
    mid = a["engine"]["ref"]
    t = eligibility.config()["model_transforms"][mid]
    lo, hi = t["age_range"]
    age = profile.get("age")
    if age is None or not (lo <= float(age) <= hi):
        raise RoutingError(409, f"age must be within {lo}-{hi} for {mid}")
    payload, snaps = {}, []
    for f in t["features"]:  # ALL features or nothing: never send subsets
        if f["source"] == "age":
            payload[f["field"]] = int(round(float(age))) if f.get("cast") == "int" else float(age)
            continue
        obs = obsmap.get(f["source"])
        if obs is None:
            raise RoutingError(409, f"missing {f['source']}: model requires all inputs")
        v = eligibility.value_in_unit(f["source"], obs, f["unit"])
        if v is None:
            raise RoutingError(409, f"cannot convert {f['source']} to {f['unit']}")
        snaps.append(_snap(f["source"], obs, f["unit"]))
        if f.get("divide_by"):
            v = v / float(f["divide_by"])
        if f.get("log"):
            if v <= 0:
                raise RoutingError(409, f"{f['source']} must be > 0 for log transform")
            v = math.log(v)
        payload[f["field"]] = round(v, 6)
    if len(payload) != len(t["features"]):
        raise RoutingError(500, "internal: incomplete model payload")
    try:
        r = httpx.post(t["endpoint"], json=payload, timeout=httpx.Timeout(20.0, connect=3.0))
        body = r.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RoutingError(503, f"model service {mid} unavailable", type(exc).__name__)
    if r.status_code != 200 or t["response_key"] not in body:
        raise RoutingError(502, f"model service {mid} returned an error", body.get("error") if isinstance(body, dict) else None)
    pred = float(body[t["response_key"]])
    warnings = [CRP_WARNING]
    if not (0 < pred < 130):
        warnings.append("Model output is outside a physiologically plausible age range, so it is not interpretable.")
    result = {"biological_age_years": round(pred, 2), "chronological_age_years": age,
              "difference_years": round(pred - float(age), 2), "model_payload": payload,
              "crp_convention": t["crp_convention"]}
    text = (f"The {mid} model estimated a biological age of {pred:.1f} years, against a chronological age of {age}. "
            "This is an unvalidated research estimate, not a diagnosis.")
    return result, snaps, warnings, f"{t['registry_model_id']} ({t['endpoint']})", text


def _formula(a, obsmap, profile):
    ref = a["engine"]["ref"]
    F = formulas.FORMULAS[ref]
    kwargs, snaps = {}, []
    for arg, (src, unit) in F["inputs"].items():
        if src in ("age", "sex"):
            v = profile.get(src)
            if v is None:
                raise RoutingError(409, f"missing {src}")
            kwargs[arg] = float(v) if src == "age" else v
            continue
        obs = obsmap[src]
        v = eligibility.value_in_unit(src, obs, unit)
        if v is None:
            raise RoutingError(409, f"cannot convert {src} to {unit}")
        kwargs[arg] = v
        snaps.append(_snap(src, obs, unit))
    try:
        res = F["fn"](**kwargs)
    except (ValueError, OverflowError) as exc:
        raise RoutingError(409, f"formula cannot be computed: {exc}")
    res = {**res, "formula": ref, "citation": F["citation"]}
    warnings = []
    if ref == "phenoage_levine_2018":
        text = (f"Levine 2018 Phenotypic Age is {res['phenotypic_age_years']} years, against a chronological age of "
                f"{kwargs['age_years']:g} ({res['age_acceleration_years']:+} years). This is a research and wellness measure.")
    elif ref == "egfr_ckdepi_2021":
        text = (f"Estimated GFR (CKD-EPI 2021) is {res['egfr_ml_min_1_73m2']} mL/min/1.73m2, KDIGO GFR category "
                f"{res['kdigo_gfr_category']}. Confirm with a clinician. CKD staging needs albuminuria and chronicity.")
    elif ref == "homa_ir_matthews_1985":
        text = f"HOMA-IR is {res['homa_ir']}. No diagnostic threshold is applied, because cut-offs vary by population."
    else:
        text = ""
    return res, snaps, warnings, F["version"], text


def _panel(a, obsmap, profile):
    markers = []
    for g in a.get("alternatives", []):
        markers += [b for b in g if b not in markers]
    markers += [b for b in a.get("required", []) + a.get("optional", []) if b not in markers]
    rows, snaps = [], []
    for bid in markers:
        b = registry.get_biomarker(bid) or {}
        obs = obsmap.get(bid)
        if obs is None:
            rows.append({"biomarker_id": bid, "name": b.get("name", bid), "status": "missing"})
            continue
        s = _snap(bid, obs)
        snaps.append(s)
        rows.append({"biomarker_id": bid, "name": b.get("name", bid), "status": "present", "value": obs.get("value"),
                     "value_text": obs.get("value_text"), "unit": obs.get("unit"),
                     "ref_low": obs.get("ref_low"), "ref_high": obs.get("ref_high"), "ref_text": obs.get("ref_text"),
                     "ref_source": obs.get("ref_source"), "flag": obs.get("flag") or "unknown",
                     "collected_at": obs.get("collected_at")})
    present = [r for r in rows if r["status"] == "present"]
    out_of_range = [r for r in present if r["flag"] in ("low", "high", "abnormal")]
    unknown = [r for r in present if r["flag"] == "unknown"]
    res = {"markers": rows, "summary": {"present": len(present), "missing": len(rows) - len(present),
                                        "out_of_range": len(out_of_range), "no_reference": len(unknown)}}
    parts = [f"{len(present)} of {len(rows)} panel markers are available."]
    if out_of_range:
        parts.append("Outside the reference range: " + ", ".join(f"{r['name']} ({r['flag']})" for r in out_of_range) + ".")
    else:
        parts.append("No available marker is flagged outside its reference range.")
    if unknown:
        parts.append(f"{len(unknown)} value(s) have no reference range and cannot be flagged.")
    warnings = []
    if unknown:
        warnings.append("Some values have no reference range.")
    return res, snaps, warnings, f"descriptive-1.0.0+registry-{registry.registry_version()}", " ".join(parts)


def run(pid: str, assessment_id: str) -> dict:
    a = eligibility.get_assessment(assessment_id)
    if a is None:
        raise RoutingError(404, "unknown assessment")
    if a["output_type"] == "unsupported":
        raise RoutingError(422, "assessment unsupported", {"limitations": a["limitations"]})
    profile = store.get_profile(pid)
    obsmap = store.latest_observation_map(pid)
    elig = eligibility.check(obsmap, assessment_id, profile=profile, extracted=store.extracted_observation_map(pid))
    if not elig["can_run"]:
        raise RoutingError(409, elig["reason"], elig)
    etype = a["engine"]["type"]
    if etype == "model":
        result, snaps, warnings, mver, text = _model(a, obsmap, profile)
    elif etype == "formula":
        result, snaps, warnings, mver, text = _formula(a, obsmap, profile)
    elif etype == "descriptive":
        result, snaps, warnings, mver, text = _panel(a, obsmap, profile)
    else:
        raise RoutingError(422, "no engine")
    w = _date_spread_warning(snaps)
    if w:
        warnings.append(w)
    rec = {"id": "asr_" + secrets.token_hex(8), "assessment_id": assessment_id, "assessment_name": a["name"],
           "assessment_version": a["version"], "clinical_review_status": a["clinical_review_status"],
           "created_at": _now(), "output_type": a["output_type"], "engine": a["engine"],
           "inputs_snapshot": {"profile": {k: profile.get(k) for k in ("age", "sex", "height_cm", "weight_kg")},
                               "observations": snaps},
           "result": result, "interpretation_text": text, "limitations": a["limitations"],
           "model_version": mver, "warnings": warnings, "evidence": a.get("evidence", [])}
    store.save_assessment(pid, rec)
    return rec
