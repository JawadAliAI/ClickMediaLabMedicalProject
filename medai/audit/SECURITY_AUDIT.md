# Security and Privacy Audit

Overall posture: **demo-grade**. There is no authentication on any API, no patient isolation, and PHI sits in plaintext JSON and is sent to third parties. Treat this as not deployable beyond localhost.

## 1. Authentication and authorization
- **None** on the gateway, ProWellChatDoc, the Insight API, either bio-age service, or the DocAva backend. No FastAPI `Depends` security, no Express middleware.
- DocAva's Firebase auth is client-side only (`PrivateRoute.jsx`), and the backend never verifies a token. `AuthContext.jsx:25,57` return dummy users, and `:75-76` auto-log in as `demo-user` when the Firebase config is missing.
- **IDOR:** `user_id` is a client-supplied path or body value everywhere (`app.py:517,602,615,625,643,654`). The combined UI derives it from the typed name (`index.html:189,192`). Anyone who knows or guesses a name (for example `jawad`, `demo`) can read, overwrite, or delete that patient's history and profile through the gateway (`gateway.py:70-72` forwards every method).

## 2. Path traversal / file injection
`get_local_path` builds `os.path.join("data", f"{collection}_{doc_id}.json")` from the raw `user_id` (`app.py:367-368`). On Windows, a `user_id` containing `..\` or `/../` segments resolves lexically, which allows read, write, or delete of arbitrary `*.json` files relative to the service cwd (`save_local_json:370`, `delete_local_json:388`). FastAPI path params do not decode `%2F` into separators, but the POST `/chat` body `user_id` is unrestricted.

## 3. CORS and network exposure
- `allow_origins=["*"]` together with `allow_credentials=True` (`ProWellChatDoc/app.py:67-73`). Also `*` in the Insight API (`:17-18`), bio-age XGB (`main.py:20-25`), and DocAva `cors()` (`server.js:18`).
- Every service binds `0.0.0.0` (`start_all.ps1:20,25`), so anyone on the LAN can call the backends directly and bypass the gateway.

## 4. Upload and input handling
- `/stt` (chat) accepts unlimited-size uploads with no type check. The temp file leaks on error (`app.py:705-729`).
- DocAva `/sts` accepts 50 MB JSON bodies (`server.js:16`). The audio goes to ffmpeg through `exec` with interpolated paths that the server generates, which is safe from injection, but there is no rate limit, so a DoS is possible.
- Chat `/tts` creates WAV temp files that are never deleted (`app.py:686-696`), so disk use grows without bound.
- Insight and bio-age: no plausibility bounds (bio-age v2 accepts any float). The Insight API fills omitted values with defaults.
- No rate limiting anywhere. The OpenAI cost exposure is unbounded, made worse by full-history replay.

## 5. Secrets on disk
- `.env` files with `OPENAI_API_KEY` **set** in ProWellChatDoc, the Insight API, and DocAva backend. `GEMINI_API_KEY` is also **set** (unused). These are plaintext keys in a Downloads folder. Not a git repo, so there is no commit leak yet, but there is no `.gitignore` protection to rely on.
- `DocAva/apps/backend/serviceAccountKey.json` is a **Google service-account private key** on disk and is not used by the code. Rotate it and remove it.
- Recommendation: rotate all keys if this folder was ever shared or zipped. Use a secret manager or OS keychain and keep `.env.example` only.

## 6. PHI handling
- **At rest:** plaintext JSON under `ProWellChatDoc/data/` (profiles, symptoms, full transcripts). No encryption, no access control.
- **In logs:** DocAva logs full user utterances and bot replies (`server.js:94,100,159,164`; `customAPI.mjs:305` logs the STT result). ProWellChatDoc prints exceptions that may contain content (`app.py:580,598`).
- **Error leakage:** `HTTPException(detail=str(e))` returns internal errors to clients (`app.py:581,599`; `Insight app.py:901`).
- **To third parties:** the full transcript plus the patient summary go to OpenAI on every turn. Labs go to OpenAI. Voice and text go to Google (gTTS, recognize_google). There is no consent screen, no BAA/DPA reference, no minimization or pseudonymization, and the patient `name` is stored and could be sent.
- **Audit log:** none. There is no record of who accessed or changed which patient record.
- **Retention:** indefinite, with no TTL.
- **Deletion:** only `DELETE /chat-history/{id}`. There is no patient-data delete and no Firestore cascade. Temp audio persists.

## 7. LLM-specific risks
- **Prompt injection:** user messages and stored `patient_profile` strings (writable by anyone via `POST /patient-data/{id}`) are concatenated into the system prompt (`app.py:535-543`). An attacker can plant instructions in another patient's profile (stored injection plus IDOR). No delimiting or sanitization.
- **Unsafe defaults:** the Insight API turns missing labs into normal values, which can produce false reassurance (see ISS-004).
- **No emergency guardrail:** a user reporting red-flag symptoms gets the "ask one question at a time" flow (`app.py:107-137`). The avatar has only "recommend seeing a doctor for anything serious".
- **Output rendering:** the combined UI uses `textContent` and `esc()` for LLM output (`index.html:156,186`), so no XSS was found there. The `format=html` summary renders markdown to HTML server-side (`app.py:357-363`) from user-controlled profile strings, so it is stored XSS if any client injects it as HTML.

## 8. Recommendations (priority order)
1. Put auth in front of everything: the gateway issues and verifies a session or JWT (or verifies a Firebase ID token), derives `patient_id` server-side, and backends accept only gateway traffic (bind 127.0.0.1 plus a shared internal token).
2. Validate `user_id` against `^[a-z0-9_-]{1,64}$`, or better, replace it with server-generated UUIDs.
3. Restrict CORS to known origins and drop `allow_credentials` when using a wildcard.
4. Remove `serviceAccountKey.json`, rotate keys, and use `.env.example`.
5. Redact PHI from logs and return generic error messages.
6. Add an emergency red-flag pre-filter before the LLM call (a deterministic keyword or classifier step that returns a fixed escalation message).
7. Add an audit log (who, patient, action, timestamp) plus retention and deletion endpoints that cover profile, history, and predictions.
8. Make Insight fields `Optional` with no defaults, and send only provided values.
9. Add rate limits and request size limits, and clean up temp files.
10. Document the OpenAI and Google data flows and get user consent. Consider zero-retention or enterprise endpoints.
