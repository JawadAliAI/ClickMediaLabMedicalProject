# MedAI v2 — Shared Contract (all wave-2 agents MUST follow)

Root: `c:\Users\Dell\Downloads\Medical project`. Python: `.venv\Scripts\python.exe`. Package root `medai/` (add `medai/__init__.py`).
Wave-1 evidence (read, don't rewrite): `medai/registry/*` (136 biomarkers), `medai/models/*` (model registry/audit), `medai/audit/*` (platform, security, ISSUES.json, CHATBOT_TOOLS_DESIGN.md).

## Ground rules (medical safety)
- Never invent values, ranges, probabilities, disease predictions, organ ages. Missing = missing.
- Only real models: `bioage_xgb` (port 8002), `bioage_v2` (8003), plus deterministic validated formulas implemented in code (e.g. Levine PhenoAge closed form, CKD-EPI 2021 eGFR) with formula version + citation. LLM output is *explanation only*, never a score.
- Tumor markers: descriptive only, never "detects/excludes cancer".
- Unsupported assessments must be explicit (`output_type: "unsupported"` with reason).
- Do not break the running demo (ports 8001-8003, 8010, 9100, 3100, 5173). Existing `combined/static/index.html` stays working.

## File ownership (do not edit files owned by another agent)
| Owner | Files |
|---|---|
| CORE | `medai/__init__.py`, `medai/config/**`, `medai/core/**`, `medai/api.py`, `combined/gateway.py` (only to mount `medai.api.router`) |
| EXTRACT | `medai/extraction/**` |
| CHAT | `medai/chat/**`, `DocAva/apps/backend/modules/customAPI.mjs`, `DocAva/apps/backend/.env` |
| UI | `combined/static/assess.html`, `combined/static/assess.js`, `combined/static/assess.css`, and one nav link in `combined/static/index.html` |
| SECURITY | `ProWellChatDoc/app.py`, `LLMSMedicalnsightAPIWithJSONRefRanges/app.py`, `Biological_age/Modelapi.py`, `Biological_Age_Prediction/main.py`, `medai/security/**` |
Shared data dir `medai/data/` is written only via `medai/core/store.py`.

## Routers
`medai/api.py` (CORE) defines `router = APIRouter(prefix="/api/v2")` and includes, if importable, `medai.extraction.router.router` and `medai.chat.router.router` (each an `APIRouter` with NO prefix; paths below are relative to /api/v2). `combined/gateway.py` adds the repo root to `sys.path` and `app.include_router(medai.api.router)`.

## Auth (demo-grade but real isolation)
`POST /patients {display_name}` → `{patient_id, token}`. patient_id = server-generated `p_<12 hex>`. Every `/patients/{pid}/...` call requires header `X-Patient-Token`; CORE provides dependency `medai.core.auth.require_patient(pid, token) -> pid` (constant-time compare; 401/404). Validate pid regex `^p_[0-9a-f]{12}$` (prevents path traversal).

## Core data shapes (JSON)
Observation:
```
{ "id": "obs_<hex>", "patient_id": "...", "biomarker_id": "<registry id>", "raw_name": "...",
  "value": 4.2|null, "value_text": "Positive"|null, "unit": "g/dL",
  "canonical_value": 42.0|null, "canonical_unit": "g/L"|null,
  "ref_low": null, "ref_high": null, "ref_text": null, "ref_source": "report|registry|null",
  "flag": "low|normal|high|abnormal|unknown",
  "collected_at": "YYYY-MM-DD"|null,
  "source": {"type": "manual|document", "document_id": null, "page": null, "raw_text": null, "confidence": 0.0-1.0},
  "status": "extracted|confirmed|rejected", "created_at": "ISO", "supersedes": null }
```
Patient profile: `{patient_id, display_name, age, sex: "male|female|null", height_cm, weight_kg}` (age/sex are general inputs).
Assessment profile (config, `medai/config/assessments.json`):
```
{ "id": "endo.diabetes.glycemic", "name": "...", "specialty": "endocrinology", "subspecialty": "...", "condition": "diabetes",
  "description": "...", "general_inputs": ["age","sex"], "required": ["hba1c", ...], "optional": [...],
  "alternatives": [["fasting_glucose","hba1c"]], "units": {"hba1c": "%"}, "validation": {...},
  "engine": {"type": "model|formula|descriptive|unsupported", "ref": "bioage_xgb|phenoage_levine_2018|egfr_ckdepi_2021|null"},
  "output_type": "biological_age|clinical_score|lab_panel|unsupported", "eligibility": "...", "limitations": ["..."],
  "evidence": ["..."], "clinical_review_status": "unreviewed|reviewed", "version": "1.0.0" }
```
Classification tree (`medai/config/classification.json`): specialties → subspecialties → conditions → assessment ids.

## Python API of `medai.core.store` (CORE implements; others import)
```
create_patient(display_name) -> {patient_id, token}
get_profile(pid) / update_profile(pid, dict)
get_observations(pid, status=None) -> list[Observation]
add_observations(pid, list[dict]) -> list[Observation]   # never overwrites confirmed; adds new with supersedes
confirm_observations(pid, ids, corrections: dict[id, dict]|None) -> list
latest_observation_map(pid) -> dict[biomarker_id, Observation]  # confirmed, newest collected_at
save_document(pid, filename, bytes, meta) -> document_id ; list_documents(pid)
save_assessment(pid, snapshot) -> assessment_id ; list_assessments(pid) ; get_assessment(pid, aid)
```
`medai.core.registry`: `get_biomarker(id)`, `resolve_alias(name) -> id|None` (case/space/punct-insensitive over name+aliases+abbreviations), `convert(id, value, from_unit) -> (value, canonical_unit)|None`, `reference_range(id, age, sex)`.
`medai.core.eligibility`: `check(pid_or_obsmap, assessment_id) -> {assessment_id, can_run, missing_required[], invalid[], available[], optional_available[], needs_confirmation[], reason}`; `available_assessments(pid) -> list[{assessment_id, status: available|partial|unsupported|review, missing_required}]`.
`medai.core.routing`: `run(pid, assessment_id) -> AssessmentResult` (snapshots inputs, calls model/formula, saves).
AssessmentResult: `{assessment_id, id, created_at, output_type, engine, inputs_snapshot, result: {...}, interpretation_text, limitations[], model_version, warnings[]}`.

## HTTP endpoints (/api/v2)
CORE: `GET /registry/biomarkers`, `GET /classification`, `GET /assessments`, `GET /assessments/{aid}`, `POST /patients`, `GET|PATCH /patients/{pid}/profile`, `GET|POST /patients/{pid}/observations`, `POST /patients/{pid}/observations/confirm {ids, corrections}`, `GET /patients/{pid}/eligibility/{aid}`, `GET /patients/{pid}/available-assessments`, `POST /patients/{pid}/assessments/{aid}/run`, `GET /patients/{pid}/assessments`, `GET /patients/{pid}/assessments/{id}`.
EXTRACT: `POST /patients/{pid}/documents` (multipart `file`) → `{document_id, observations:[Observation status=extracted], warnings[]}`; `GET /patients/{pid}/documents`.
CHAT: `POST /patients/{pid}/chat {message, context:{assessment_id?, specialty?}, mode: "text|voice"}` → `{reply, sources:[{type: observation|assessment|registry|knowledge, ref}], tool_calls:[name], safety:{escalated: bool, reason}}`.
