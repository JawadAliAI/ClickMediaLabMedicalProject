# MedAI Suite (combined demo)

One web UI + gateway (FastAPI, port 9100) in front of the existing services:

| Tab / route | Backend | Port |
|---|---|---|
| AI Doctor Chat - `/api/chat/*` | ProWellChatDoc (`app:app`) | 8000 |
| Lab Report Analysis - `/api/insight` | LLMSMedicalnsightAPIWithJSONRefRanges (`app:app`) `/predict` | 8001 |
| Lab Report Analysis - `/api/bioage/xgb` | Biological_Age_Prediction (`main:app`) `/predict` | 8002 |
| Lab Report Analysis - `/api/bioage/v2` | Biological_age (`Modelapi:app`) `/predict` | 8003 |
| Avatar Doctor | DocAva frontend (iframe) | 5173 |

Other gateway routes: `/api/health` (up/down per backend), `/api/ranges` (reference ranges read from the Insight API source), `/api/config`.

## Run
```powershell
powershell -ExecutionPolicy Bypass -File .\start_all.ps1   # starts 8000-8003 + gateway
# or only the gateway:
..\.venv\Scripts\python.exe gateway.py
```
Open http://localhost:9100. Backends need their own API keys/.env as before (Gemini etc.).
Override backend URLs with env vars `CHAT_URL`, `INSIGHT_URL`, `BIO_XGB_URL`, `BIO_V2_URL`, `AVATAR_URL`.

## Unit conversions (Lab tab)
The form uses conventional US lab units (same as the Insight API). For the bio-age models:
- albumin g/dL x 10 -> g/L; creatinine mg/dL x 88.42 -> umol/L; glucose mg/dL / 18.016 -> mmol/L; WBC 10^3/uL = 10^9/L
- **CRP assumption:** the form takes hs-CRP in **mg/L**. Both models follow the NHANES/PhenoAge convention of CRP in **mg/dL**
  (XGB service documents `lncrp` as ln(CRP mg/dL)), so `crp_mgdl = mg/L / 10` and `lncrp = ln(mg/L / 10)`.
  If your XGB model was trained on ln(mg/L), set `CRP_LN_DIVISOR = 1` in `static/index.html`.

If a backend is down the gateway returns HTTP 503 `{"error": "...service is unavailable"}` and the UI shows it inline; the status bar refreshes every 15 s.
