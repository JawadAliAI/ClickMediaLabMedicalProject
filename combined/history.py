"""Analysis history store: GET/POST/DELETE /api/history. One JSON file, atomic writes."""
import json
import os
import secrets
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

DATA = Path(__file__).resolve().parent / "data"
FILE = DATA / "history.json"
MAX_ENTRIES = 500
MAX_BYTES = 2 * 1024 * 1024
_lock = threading.Lock()
router = APIRouter()


def _read() -> list:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _write(items: list) -> None:
    DATA.mkdir(exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=DATA, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)
    os.replace(tmp, FILE)


def _summary(e: dict) -> dict:
    return {k: e.get(k) for k in ("id", "created_at", "kind", "patient", "department", "department_label", "ages", "entered_count")}


@router.get("/api/history")
def list_history(patient_id: str = ""):
    items = [e for e in _read() if not patient_id or (e.get("patient") or {}).get("id") == patient_id]
    return {"entries": [_summary(e) for e in reversed(items)]}


@router.get("/api/history/{hid}")
def get_history(hid: str):
    for e in _read():
        if e.get("id") == hid:
            return e
    raise HTTPException(404, "History entry not found")


@router.post("/api/history")
async def add_history(request: Request):
    raw = await request.body()
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "History entry too large")
    try:
        body = json.loads(raw)
    except ValueError:
        raise HTTPException(400, "Invalid JSON")
    if not isinstance(body, dict) or not isinstance(body.get("patient"), dict):
        raise HTTPException(422, "patient is required")
    entry = {k: body.get(k) for k in ("kind", "patient", "department", "department_label", "ages", "entered", "assessments", "insight", "details")}
    entry["id"] = "h_" + secrets.token_hex(8)
    entry["created_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    entry["entered_count"] = len(body.get("entered") or [])
    with _lock:
        items = _read()
        items.append(entry)
        _write(items[-MAX_ENTRIES:])
    return {"id": entry["id"], "created_at": entry["created_at"]}


@router.delete("/api/history/{hid}")
def delete_history(hid: str):
    with _lock:
        items = _read()
        kept = [e for e in items if e.get("id") != hid]
        if len(kept) == len(items):
            raise HTTPException(404, "History entry not found")
        _write(kept)
    return {"deleted": hid}
