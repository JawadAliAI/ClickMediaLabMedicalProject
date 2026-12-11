"""MedAI v2 HTTP API (mounted by combined/gateway.py under /api/v2)."""
from __future__ import annotations

import logging
from typing import Any, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from .core import eligibility, registry, routing, store
from .core.auth import require_patient

log = logging.getLogger("medai.api")
router = APIRouter(prefix="/api/v2", tags=["medai-v2"])


class NewPatient(BaseModel):
    display_name: Optional[str] = Field(default=None, max_length=80)


class ProfilePatch(BaseModel):
    display_name: Optional[str] = Field(default=None, max_length=80)
    age: Optional[float] = None
    sex: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None


class ObsIn(BaseModel):
    biomarker_id: Optional[str] = None
    raw_name: Optional[str] = None
    value: Optional[float] = None
    value_text: Optional[str] = Field(default=None, max_length=200)
    unit: Optional[str] = Field(default=None, max_length=40)
    ref_low: Optional[float] = None
    ref_high: Optional[float] = None
    ref_text: Optional[str] = Field(default=None, max_length=200)
    collected_at: Optional[str] = Field(default=None, max_length=10)
    status: Optional[str] = None


class ObsBatch(BaseModel):
    observations: list[ObsIn] = Field(max_length=500)


class Confirm(BaseModel):
    ids: list[str] = []
    corrections: Optional[dict[str, dict[str, Any]]] = None


@router.get("/registry/biomarkers")
def biomarkers():
    return {"version": registry.registry_version(), "biomarkers": registry.all_biomarkers()}


@router.get("/classification")
def classification():
    return eligibility.classification()


@router.get("/assessments")
def assessments():
    return {"assessments": eligibility.list_assessments()}


@router.get("/assessments/{aid}")
def assessment(aid: str):
    a = eligibility.get_assessment(aid)
    if not a:
        raise HTTPException(404, "unknown assessment")
    return a


@router.post("/patients")
def create_patient(body: NewPatient = Body(default=NewPatient())):
    return store.create_patient(body.display_name)


@router.get("/patients/{pid}/profile")
def get_profile(pid: str = Depends(require_patient)):
    return store.get_profile(pid)


@router.patch("/patients/{pid}/profile")
def patch_profile(body: ProfilePatch, pid: str = Depends(require_patient)):
    try:
        return store.update_profile(pid, body.model_dump(exclude_unset=True))
    except store.StoreError as e:
        raise HTTPException(422, str(e))
    except (TypeError, ValueError) as e:
        raise HTTPException(422, f"invalid value: {e}")


@router.get("/patients/{pid}/observations")
def get_obs(pid: str = Depends(require_patient), status: Optional[str] = Query(default=None)):
    return {"observations": store.get_observations(pid, status)}


@router.post("/patients/{pid}/observations")
def add_obs(body: ObsBatch, pid: str = Depends(require_patient)):
    items = []
    for o in body.observations:
        d = o.model_dump()
        d["source"] = {"type": "manual", "confidence": 1.0}
        if d.get("status") not in ("extracted", "confirmed"):
            d["status"] = "confirmed"  # manually entered by the patient = confirmed
        items.append(d)
    saved = store.add_observations(pid, items)
    unresolved = [s["raw_name"] or s.get("biomarker_id") for s in saved if not s.get("biomarker_id")]
    return {"observations": saved, "warnings": [f"unrecognised biomarker: {u}" for u in unresolved]}


@router.post("/patients/{pid}/observations/confirm")
def confirm(body: Confirm, pid: str = Depends(require_patient)):
    return {"observations": store.confirm_observations(pid, body.ids, body.corrections)}


@router.get("/patients/{pid}/eligibility/{aid}")
def elig(aid: str, pid: str = Depends(require_patient)):
    if not eligibility.get_assessment(aid):
        raise HTTPException(404, "unknown assessment")
    return eligibility.check(pid, aid)


@router.get("/patients/{pid}/available-assessments")
def available(pid: str = Depends(require_patient)):
    return {"assessments": eligibility.available_assessments(pid)}


@router.post("/patients/{pid}/assessments/{aid}/run")
async def run(aid: str, pid: str = Depends(require_patient)):
    try:
        return await run_in_threadpool(routing.run, pid, aid)
    except routing.RoutingError as e:
        raise HTTPException(e.status, {"message": e.message, "detail": e.detail})


@router.get("/patients/{pid}/assessments")
def list_runs(pid: str = Depends(require_patient)):
    return {"assessments": store.list_assessments(pid)}


@router.get("/patients/{pid}/assessments/{rid}")
def get_run(rid: str, pid: str = Depends(require_patient)):
    r = store.get_assessment(pid, rid)
    if not r:
        raise HTTPException(404, "assessment result not found")
    return r


for _mod in ("medai.extraction.router", "medai.chat.router"):
    try:
        import importlib
        router.include_router(importlib.import_module(_mod).router)
    except Exception as exc:  # optional sub-routers built by other agents
        log.warning("optional router %s not mounted: %s", _mod, exc)
