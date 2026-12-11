"""Demo-grade but real per-patient isolation via X-Patient-Token."""
from __future__ import annotations

import hmac

from fastapi import Header, HTTPException, Path

from . import store


def verify(pid: str, token: str | None) -> bool:
    if not store.valid_pid(pid) or not token:
        return False
    h = store.get_token_hash(pid)
    if not h:
        return False
    return hmac.compare_digest(h, store.hash_token(token))


def require_patient(pid: str = Path(..., description="patient id"),
                    x_patient_token: str | None = Header(default=None, alias="X-Patient-Token")) -> str:
    """FastAPI dependency. 404 for malformed/unknown pid, 401 for missing/bad token."""
    if not store.valid_pid(pid) or not store.patient_exists(pid):
        raise HTTPException(status_code=404, detail="patient not found")
    if not x_patient_token:
        raise HTTPException(status_code=401, detail="missing X-Patient-Token")
    if not verify(pid, x_patient_token):
        raise HTTPException(status_code=401, detail="invalid token")
    return pid
