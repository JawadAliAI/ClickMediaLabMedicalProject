# MedAI Platform Audit (chatbot, avatar, API, data)

Scope: read-only audit of `ProWellChatDoc`, `LLMSMedicalnsightAPIWithJSONRefRanges`, `Biological_Age_Prediction`, `Biological_age`, `DocAva` (backend and frontend) and `combined/`. Audit date 2026-12-11. All line numbers refer to files as they were on disk at audit time.

## 1. Current architecture

```
Browser (combined/static/index.html, served by gateway :9100)
  ├─ Chat tab ──► /api/chat/{path} ──► ProWellChatDoc :8010 (/chat, /chat-history, /patient-*, /tts, /stt)
  │                                       └─ OpenAI gpt-4o-mini; storage = data/*.json (or Firestore if FIREBASE_CREDENTIALS)
  ├─ Lab tab ───► /api/insight ───────► Insight API :8001 /predict ──► OpenAI gpt-4o-mini (stateless, nothing stored)
  │             ► /api/bioage/xgb ────► Biological_Age_Prediction :8002 /predict (XGBoost xgb_model_reg.pkl)
  │             ► /api/bioage/v2 ─────► Biological_age :8003 /predict (model.pkl + scaler.pkl)
  │             ► /api/ranges ────────► gateway AST-parses the `ref` dict out of the Insight API's source
  └─ Avatar tab ► <iframe> DocAva frontend :5173 (React/Vite, Firebase auth with demo fallback)
                     └─ POST /tts or /sts ──► DocAva backend :3100 (Express)
                           ├─ STT: local Whisper subprocess (utils/stt_whisper_service.py)
                           ├─ Chat: customAPI.chat() ── direct OpenAI call (CHAT_API_URL is unset), with no history and no patient context
                           └─ TTS: Piper subprocess + lip-sync ──► audio + visemes
```

The services share no user identity, auth, or storage. The gateway (`combined/gateway.py`) is a thin proxy. It does no auth, validation, or logging of request bodies (`gateway.py:41-57`). Every Python service and the gateway bind `0.0.0.0` (`combined/start_all.ps1:20,25`).

## 2. Feature status

| Feature | Status | Evidence |
|---|---|---|
| Text chatbot (doctor persona) | Complete (basic) | `ProWellChatDoc/app.py:507-599` |
| Persistent chat history | Complete (single full-transcript doc per user) | `app.py:425-466` |
| Patient profile / labs used as chat context | Partial: no UI writes a profile, and stored demo patients hold only `new_symptoms` | `app.py:257-355`, `:625-641`; `data/patients_demo.json` |
| Symptom capture | Partial: 8-keyword heuristic appends the raw message | `app.py:529-532` |
| RAG / embeddings / vector DB | Missing: none anywhere | grep found no embedding or vector-store libraries |
| LLM tool / function calling | Missing | no `tools=` or `tool_choice` in any repo |
| Emergency escalation | Missing: prompt-only "When to see a real doctor" section; no red-flag detector or hard-coded emergency response | `app.py:162-163` |
| Chat TTS (gTTS + ffmpeg) / STT (Google free API) | Complete; both call third-party services | `app.py:676-729` |
| Lab insight (LLM report) | Complete but unsafe: missing biomarkers silently get "normal" defaults | `Insight app.py:38-171` (104 `Field(default=...)`) |
| Insight report parsing | Partial: markdown-to-JSON regex; the table branch would crash | `Insight app.py:656-784`, KeyError at `:776` |
| Bio-age XGB | Complete (no units or range validation beyond gt=0) | `Biological_Age_Prediction/main.py:28-67` |
| Bio-age v2 | Complete (no validation; errors return 200 with `{"error"}`) | `Biological_age/Modelapi.py:35-86` |
| Reference ranges | Complete (static dict, age and gender filtered) | `Insight app.py:~180-605`, `get_reference:607` |
| Avatar (3D, lip-sync, STT/TTS) | Complete for speech; chat is shallow | `DocAva/apps/backend/server.js:82-203` |
| Avatar using the central chatbot | Missing: direct OpenAI call | `customAPI.mjs:200-221` |
| Document / report upload, OCR, PDF parsing | Missing: none exists anywhere. The only uploads are audio (`/stt` file, `/sts` base64) | n/a |
| Auth (Python APIs, gateway) | Missing | no auth dependency in any FastAPI app |
| Auth (DocAva) | Frontend-only, with demo bypass | `AuthContext.jsx:25,57,75-76` |
| Patient isolation | Missing: `user_id` comes from the client (name slug in the UI) | `index.html:189,192` |
| Prediction or insight persistence and history | Missing: results are not stored | Insight and bio-age handlers return without saving |
| Report comparison over time | Missing | n/a |
| Audit logging, retention, deletion | Missing except DELETE chat-history (`app.py:615-622`). There is no patient-data delete. | n/a |
| Automated tests | Missing: no project tests (only the vendored Rhubarb tests) | `find` for test files |

## 3. Chatbot deep-dive (ProWellChatDoc)

- **Provider and model:** OpenAI `gpt-4o-mini` (`app.py:33-34`), with `temperature=0.7` and `max_tokens=1024` (`:575-577`). Comments and the docstring still say "Gemini" (`:25`, `:513`, `:537`). `GEMINI_API_KEY` is still set in `.env` but unused.
- **System prompt:** `DOCTOR_SYSTEM_PROMPT` (`app.py:91-205`). It defines the "Dr. HealBot" persona and injects `{patient_summary}`. The placeholder is never `.format()`-ed, so the literal `{patient_summary}` text reaches the model, and the summary is appended again at `:543`. The prompt asks one question at a time, refuses non-medical topics, and runs three phases: gather, clarify, then a final structured answer (Possible Causes, OTC Medication, Lifestyle, When to See a Doctor, Follow-up). It has an "Instructor mode" for general questions, uses soft language, and gives no definitive diagnosis. It also says NO emojis and NO markdown, yet the template itself uses emoji headers, and `generate_patient_summary` emits emoji and markdown (`:262-353`). A second instruction block at `:538-561` repeats the flow and says to limit clarifying questions to 3-4, which partly contradicts the "2-3" in the main prompt (`:132`).
- **Medical safety rules in the prompt:** soft language, OTC-only medication advice with allergy and medication-interaction checks, a "not a substitute" disclaimer, and warning signs. There is **no emergency escalation rule** (for example chest pain, stroke signs, suicidal ideation leading to "call emergency services now"). Nothing post-processes or filters the output.
- **History storage:** the whole transcript is stored as one document `{"messages":[{"role","content"}], "last_updated"}`. It goes to Firestore `chat_history/{user_id}` when `db` is set, otherwise to `data/chat_history_{user_id}.json` (`:367-368`, `:425-439`). Every turn replays the **entire unbounded history** to OpenAI (`:571-573`), so context growth, latency, and cost are unbounded. There are no timestamps or message IDs per message. There is no locking, so concurrent requests can lose writes.
- **Patient context:** `load_patient_data` reads `patients/{user_id}` (`:412-423`). `generate_patient_summary` (`:257-355`) builds markdown from `patient_profile.{critical_medical_info, vital_risk_factors, organ_health_summary, mental_sleep_health, lifestyle, primary_health_goals}` and from `lab_test_results` string values containing high, low, elevated, or borderline (max 10). In the live demo the files contain only `new_symptoms`, so the model gets an empty header. The Lab tab results (insight and bio-age) are **never fed into the chatbot**.
- **RAG, embeddings, vector DB:** absent. **Tool calling:** absent.
- **Latency:** one synchronous OpenAI call per turn. The sync client is used inside an `async def`, which blocks the event loop for every other request (`:508`, `:575`). No streaming. Typical latency is 2-8 s and grows with history.
- **Limitations:** no auth; client-chosen `user_id`; no history truncation; no streaming; no emergency triage; no grounding; the prompt-format bug; errors leak `str(e)` to the client (`:581`, `:599`); the symptom heuristic stores any message containing "pain"; non-English is not handled even though `language` is accepted (`:79`, unused).

## 4. Avatar deep-dive (DocAva)

- **Flow:** `useSpeech.jsx` POSTs `{message, userId}` to `${VITE_API_URL}/tts` (`:289-299`) or `{audio(base64), userId}` to `/sts` (`:207-214`). `server.js:82-203` calls `customAPI.chat(message, userId)`, splits the reply into sentences, chooses an animation and expression from keywords, and calls `lipSync` (Piper TTS plus visemes).
- **Chat backend:** `customAPI.mjs:200` checks `!process.env.CHAT_API_URL && process.env.OPENAI_API_KEY`. DocAva `.env` sets PORT, OPENAI_API_KEY, and GEMINI_API_KEY but not CHAT_API_URL, so the avatar **makes its own direct OpenAI call** (`:202-213`). It uses `gpt-4o-mini`, `max_tokens 200`, and a one-line system prompt: "You are DocAva, a friendly virtual medical assistant avatar. Reply in 1-3 short spoken sentences, plain text, no markdown. Recommend seeing a doctor for anything serious." (`:209`). It sends **only the current message**: no history, no patient context, and `userId` is ignored. The fallback path (`:222-252`) would POST `/chat` to ProWellChatDoc, but its default URL is `http://127.0.0.1:8000` (`:14`) while the chat service runs on 8010.
- **userId:** set from the Firestore `users/{uid}.username` (not the uid) or `"demo_user_123"` (`ChatInterface.jsx:20-39`, `useSpeech.jsx:31`). With Firebase unset, `AuthContext.jsx:75-76` auto-logs in as `demo-user`. Every avatar user therefore shares one identity, and usernames could collide with the chat tab's name slugs.
- **Logging:** `server.js:94,100,159,164` log the full user utterance and the full bot reply (PHI) to the console.
- **Reuse plan:** set `CHAT_API_URL=http://127.0.0.1:8010` (or the gateway), add a `mode:"voice"` or `max_sentences` parameter to the central chat API, so the central backend applies the short spoken style and shares history, patient context, tools, and safety. Forward a server-verified identity (Firebase ID token, or a gateway session token) rather than a raw `userId`. See `CHATBOT_TOOLS_DESIGN.md` §6.

## 5. Data and storage

| Store | Location | Contents | Notes |
|---|---|---|---|
| Local JSON | `ProWellChatDoc/data/patients_{user_id}.json` | `{name, patient_profile{}, lab_test_results{}, new_symptoms[], last_updated}` | Plaintext PHI; the filename is derived from client input (path traversal risk) |
| Local JSON | `ProWellChatDoc/data/chat_history_{user_id}.json` | `{messages:[{role,content}], last_updated}` | Plaintext transcripts; existing files: demo, demo1, jawad |
| Firestore (optional) | collections `patients/{user_id}`, `chat_history/{user_id}` | same | Used only if `FIREBASE_CREDENTIALS` is set (`app.py:39-57`); a write failure silently falls back to local |
| Firestore (DocAva frontend) | `users/{uid}` `{uid, email, name, username, ...}` | account profile | `AuthContext.jsx:39` |
| Service-account key | `DocAva/apps/backend/serviceAccountKey.json` | Google service-account credential (present on disk) | not referenced by `server.js`; secret at rest |
| Browser localStorage | `medai_user`, `medai_name`, `medai_avatar` | identity = name slug | `index.html:183,192,376` |
| Temp files | OS temp (`/tts`, `/stt` in chat), `DocAva/apps/backend/tmp`, `audios/` | voice audio | chat `/tts` WAVs are never deleted (`app.py:686-696`); the `/stt` temp file leaks on exception |
| Logs | `combined/gateway.log`, `gateway.err.log`, console logs | access logs; DocAva logs message text | no rotation or retention |
| Not stored | insight reports, bio-age predictions | n/a | no longitudinal record, so comparison is impossible |

## 6. Tests
There are no unit, integration, or e2e tests in any project repo. The only test directory is the vendored `DocAva/Rhubarb-Lip-Sync-1.14.0-Windows/tests`.

## 7. Other notable defects
- Insight API: 104 biomarker fields have physiologically "normal" defaults (`Insight app.py:38-171`). Omitted labs are therefore sent to the LLM as real normal values, and the system prompt's example text is all "Status: Normal" (`:794-860`), which biases the output toward false reassurance.
- Insight API: `data["biomarker_table"]` is commented out at `:699`, but `:776` appends to it. Any LLM output containing a "### Tabular Mapping" table raises KeyError, which becomes HTTP 500.
- `Biological_age/Modelapi.py:85-86` returns HTTP 200 with `{"error": ...}`. `main.py` uses `gt=0` only and has no upper bounds or unit checks.
- Two bio-age models take different units and field names for the same analytes (`crp_mgdl` vs `lncrp`), and neither surfaces model limitations or confidence.
- Gateway `/api/ranges` derives clinical reference data by AST-parsing another service's source (`gateway.py:110-126`), which is fragile.
- `gateway.py:131` defaults to port 9000, but the start script uses 9100.
