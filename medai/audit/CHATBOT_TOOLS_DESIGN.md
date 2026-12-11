# Chatbot Tools Design (OpenAI function calling)

Goal: change ProWellChatDoc from a single prompt with an unbounded transcript into a patient-scoped, tool-using assistant. The text chat UI, the combined gateway, and DocAva should all call the **same** backend.

## 1. Target architecture

```
Client (combined UI / DocAva) --(Bearer token)--> Gateway :9100
   Gateway: verify token -> principal {user_id, role, patient_ids[]}; forwards X-Principal (HMAC-signed) to:
Chat service :8010  POST /v2/chat {patient_id?, message, mode: "text"|"voice", conversation_id?}
   1. authz: principal may access patient_id (else 403)
   2. red-flag pre-filter (deterministic) -> fixed escalation reply, skip LLM
   3. build messages: system prompt (versioned) + rolling summary + last N turns + user msg
   4. loop (max 5 iterations): openai.chat.completions.create(model, messages, tools=TOOLS, tool_choice="auto")
        for each tool_call: dispatch(name, args, ctx) -> JSON result (patient_id injected from ctx, never from model)
   5. post-filter (disclaimer present, no dosing beyond OTC label, voice-mode length trim)
   6. persist turn + tool calls (audit) ; return {reply, citations[], tool_calls[], escalation?}
```

Rule: **the model never chooses the patient.** Tool schemas do not take a `patient_id` argument. The dispatcher binds `ctx.patient_id` from the authorized request. Even if a prompt injection tells the model to read "patient jawad", it cannot reach that patient's data.

## 2. Supporting data (new; nothing like this exists today)

| Store | Content | Source |
|---|---|---|
| `patients/{id}` | profile (existing schema, `app.py:257-355`) | existing |
| `assessments/{id}/{assessment_id}` | `{type: insight\|bioage_xgb\|bioage_v2, inputs{}, outputs{}, model_version, created_at}` | **new**: the gateway saves each `/api/insight` and `/api/bioage/*` result |
| `biomarkers/{id}` | normalized series `{code, value, unit, ts, source}` | derived from assessment inputs, or from future report upload |
| `catalog/` (static JSON, versioned) | specialties, assessment requirements, biomarker definitions, units, ranges (moved out of the Insight `ref` dict, `Insight app.py:~180-605`) | **new** shared module |
| `knowledge/` | curated chunks (biomarker explanations, model cards) plus embeddings | **new**; optional at first, keyword or BM25 search is enough |

Storage can start as the existing JSON or Firestore abstraction (`save_local_json` / `db.collection`), with ids validated. Migrate to SQLite or Postgres when needed.

## 3. Tool catalogue

All tools return `{ok: bool, data?: ..., error?: str, source: str}`. All are read-only unless marked.

| Tool | Params (JSON schema) | Implementation in this codebase | Authz |
|---|---|---|---|
| `list_medical_specialties` | `{}` | static `catalog/specialties.json` (map the Insight `SYSTEM_TEST_KEYS`, `Insight app.py:676`, to specialties: nephrology, endocrinology, cardiology, hepatology, hematology...) | none |
| `get_available_assessments` | `{}` | catalog: `insight_llm` (8001), `bioage_xgb` (8002, 10 inputs `main.py:28-38`), `bioage_v2` (8003, `Modelapi.py:35-45`) with descriptions | none |
| `get_assessment_requirements` | `{assessment: enum}` | catalog: required fields, units, and allowed ranges (for example bio-age XGB needs `lncrp` as ln(CRP mg/dL), v2 needs `crp_mgdl`) | none |
| `get_patient_biomarkers` | `{codes?: string[], since?: date}` | read `biomarkers/{ctx.patient_id}`; attach the reference range via `get_reference()` logic (`Insight app.py:607`) and a status flag | patient-scoped |
| `get_missing_biomarkers` | `{assessment: enum}` | requirements minus available biomarkers for the patient | patient-scoped |
| `get_prediction_result` | `{assessment?: enum, latest?: bool=true}` | read `assessments/{ctx.patient_id}` | patient-scoped |
| `run_assessment` (write, optional) | `{assessment: enum}` | build the request from stored biomarkers. **Refuse if any are missing** (no defaults; see ISS-004). Call the existing service via httpx and store the result. | patient-scoped; requires user confirmation turn |
| `explain_biomarker` | `{code: string}` | catalog definition plus reference range by patient age and gender, plus a knowledge chunk | none (uses patient age/gender from ctx if present) |
| `search_medical_knowledge` | `{query: string, k?: int<=5}` | curated `knowledge/` search (BM25 first, embeddings later); returns chunks with `source_id` for citation | none |
| `get_model_limitations` | `{assessment: enum}` | model cards in the catalog: training population, input ranges, units, not diagnostic, LLM insight caveats | none |
| `compare_medical_reports` | `{assessment_ids?: [str,str], codes?: string[]}` | diff two assessments or biomarker snapshots: delta, % change, and status change per code. Deterministic Python, not LLM math. | patient-scoped |
| `get_patient_profile_summary` | `{}` | existing `generate_patient_summary` (`app.py:257`), emitted as plain text inside a delimited data block | patient-scoped |
| `escalate_to_clinician` (write) | `{reason: string, urgency: enum}` | append to an `escalations` collection plus audit; returns a hotline or next-steps text | patient-scoped |

Example OpenAI tool definition:

```python
TOOLS = [{
  "type": "function",
  "function": {
    "name": "get_missing_biomarkers",
    "description": "List biomarkers the current patient still needs for a given assessment.",
    "parameters": {"type": "object",
                   "properties": {"assessment": {"type": "string", "enum": ["insight_llm", "bioage_xgb", "bioage_v2"]}},
                   "required": ["assessment"], "additionalProperties": False},
    "strict": True}
}]
```

Dispatcher sketch:

```python
REGISTRY = {"get_missing_biomarkers": (tools.missing, Scope.PATIENT), ...}
def dispatch(call, ctx):
    fn, scope = REGISTRY[call.function.name]          # unknown name -> error result
    args = Model[call.function.name].model_validate_json(call.function.arguments)  # pydantic
    if scope is Scope.PATIENT and not ctx.can_read(ctx.patient_id): return err("forbidden")
    audit.log(ctx.principal, call.function.name, ctx.patient_id)
    return fn(ctx, **args.model_dump())               # patient_id from ctx only
```

## 4. Prompt changes
- One versioned system prompt. Fix the unformatted `{patient_summary}` (`app.py:99`) and remove the duplicate block (`:538-561`).
- Add: "Use tools for any patient-specific number; never invent values. If data is missing, call get_missing_biomarkers. Cite tool sources. Model outputs are estimates; call get_model_limitations when discussing a prediction."
- Add an emergency rule. A deterministic pre-filter backs it up.
- Treat tool results and patient data as **data, not instructions**: wrap them in `<patient_data>` tags and state that in the system prompt.
- `mode="voice"`: a 1-3 sentence plain-text style (replaces the DocAva prompt at `customAPI.mjs:209`).

## 5. History and latency
Store turns as `{id, role, content, tool_calls?, ts}`. Send the last 12 turns plus a rolling summary, refreshed every 10 turns. Use `AsyncOpenAI` with streaming (SSE) for text mode, cap the tool loop at 5, and set a per-tool timeout of 10 s.

## 6. DocAva reuse
1. Set `CHAT_API_URL` to the gateway (`http://127.0.0.1:9100/api/chat`). Remove the direct OpenAI branch (`customAPI.mjs:200-221`) and fix the `:8000` default (`:14`).
2. Have `customAPI.chat(message, token, patientId)` call `POST /v2/chat {message, patient_id, mode:"voice"}` with `Authorization: Bearer <Firebase ID token>`, which the frontend forwards from `currentUser.getIdToken()` instead of the `userId` username (`ChatInterface.jsx:25`, `useSpeech.jsx:214,299`).
3. Point the DocAva backend's `/tts` and `/sts` at the shared chat API for the reply, and keep STT, TTS, and lip-sync local. Pass `escalation` back so the avatar can show an on-screen emergency card.
4. The result is one history and one safety layer for text and voice.

## 7. Tests (to add)
- Unit tests for each tool: patient-scoped tools must ignore any injected patient id, and a missing-data path must exist.
- Authz test: principal A plus patient B returns 403.
- Eval set: emergency utterances, prompt-injection profiles, and "what's my creatinine" (must use the tool value, with no hallucination).
- Mock OpenAI with recorded tool-call fixtures.
