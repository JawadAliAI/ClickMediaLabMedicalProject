"""EXTRACT HTTP endpoints (mounted under /api/v2 by medai.api)."""
from __future__ import annotations
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from medai.core.auth import require_patient
from .pipeline import process_upload
from .validate import MAX_BYTES, UploadError

router = APIRouter(tags=["documents"])


@router.post("/patients/{pid}/documents")
async def upload_document(file: UploadFile = File(...), pid: str = Depends(require_patient)):
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 15 MB limit")
    try:
        return process_upload(pid, file.filename or "upload", data)
    except UploadError as e:
        raise HTTPException(status_code=415 if "type" in str(e) or "match" in str(e) else 400, detail=str(e))


@router.get("/patients/{pid}/documents")
def list_documents(pid: str = Depends(require_patient)):
    from medai.core import store
    docs = store.list_documents(pid)
    return {"documents": [{k: v for k, v in d.items() if k != "stored_as"} for d in docs]}
