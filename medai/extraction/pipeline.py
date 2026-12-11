"""validate -> extract -> parse (pure) ; process_upload additionally persists via medai.core.store."""
from __future__ import annotations
from .validate import validate_upload, UploadError  # noqa: F401
from .extract import extract
from .parse import build_observations


def parse_document(filename: str, data: bytes, registry=None, *, patient_id=None, document_id=None, age=None, sex=None):
    """Pure parse (no storage). Returns (safe_name, kind, observations, warnings)."""
    if registry is None:
        from medai.core import registry
    safe, kind = validate_upload(filename, data)
    try:
        rows, text, warnings = extract(kind, data)
    except Exception as e:  # malformed file: report, never crash the API
        return safe, kind, [], [f"Could not read {kind} file: {type(e).__name__}"]
    obs, w2 = build_observations(rows, text, registry, patient_id=patient_id, document_id=document_id, age=age, sex=sex)
    warnings = warnings + w2
    if not obs:
        warnings.append("No lab results could be extracted from this document")
    return safe, kind, obs, warnings


def process_upload(pid: str, filename: str, data: bytes) -> dict:
    from medai.core import store, registry
    safe, kind = validate_upload(filename, data)
    doc_id = store.save_document(pid, safe, data, {"kind": kind, "status": "processing"})
    try:
        prof = store.get_profile(pid) or {}
    except Exception:
        prof = {}
    _, _, obs, warnings = parse_document(safe, data, registry, patient_id=pid, document_id=doc_id,
                                         age=prof.get("age"), sex=prof.get("sex"))
    saved = store.add_observations(pid, obs) if obs else []
    if hasattr(store, "update_document_meta"):
        store.update_document_meta(pid, doc_id, {"status": "parsed", "observation_count": len(saved),
                                                  "warnings": warnings})
    return {"document_id": doc_id, "observations": saved, "warnings": warnings}
