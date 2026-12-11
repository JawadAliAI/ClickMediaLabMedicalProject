# API Inventory

No endpoint in any service requires authentication. All responses are JSON unless noted.

## Gateway — `combined/gateway.py` (:9100)
| Method | Path | Proxies to | Request | Response |
|---|---|---|---|---|
| GET | `/` | n/a | n/a | `static/index.html` |
| GET | `/static/*` | n/a | n/a | static files |
| GET | `/api/config` | n/a | n/a | `{avatar_url}` (`:65`) |
| GET/POST/DELETE | `/api/chat/{path}` | chat :8010 `/{path}` | passthrough body and query | passthrough (`:70`). This is an open proxy to every chat endpoint, including `/patient-data/*`. |
| POST | `/api/insight` | :8001 `/predict` | BiomarkerRequest | insight JSON |
| POST | `/api/bioage/xgb` | :8002 `/predict` | UserInput | `{"Predicted Biological Age of Patient": float}` |
| POST | `/api/bioage/v2` | :8003 `/predict` | InputData | `{predicted_biological_age, status}` |
| GET | `/api/health` | pings all 4 | n/a | `{gateway, services:{name:{label,url,up,status_code}}, all_up}` |
| GET | `/api/ranges` | n/a | n/a | reference-range dict AST-parsed from the Insight source |
| n/a | (any backend down) | n/a | n/a | 503 `{error, service, detail}` (`:33-38`) |

## ProWellChatDoc — `ProWellChatDoc/app.py` (:8010)
| Method | Path | Request | Response | Line |
|---|---|---|---|---|
| GET | `/` | n/a | `index.html` or health JSON | 481 |
| GET | `/ping` | n/a | `{message:"pong"}` | 502 |
| POST | `/chat` | `{message:str, user_id:str, language:str="auto"}` | `{reply, user_id, message_count}`; 500 `{detail:str(e)}` | 507 |
| GET | `/chat-history/{user_id}` | n/a | `{user_id, chat_history:[{role,content}], message_count}` | 602 |
| DELETE | `/chat-history/{user_id}` | n/a | `{message, user_id}` | 615 |
| POST | `/patient-data/{user_id}` | `{name:str, patient_profile:dict, lab_test_results:dict}` (overwrites the record) | `{message, user_id}` | 625 |
| GET | `/patient-data/{user_id}` | n/a | raw patient record or 404 | 643 |
| GET | `/patient-summary/{user_id}?format=markdown\|html` | n/a | `{summary, raw_data}` | 654 |
| POST | `/tts` | `{text, language_code="en"}` | `audio/wav` (gTTS via Google plus ffmpeg) | 676 |
| POST | `/stt` | multipart `file` (WAV) | `{transcript}` (Google Web Speech API) | 705 |

## Insight API — `LLMSMedicalnsightAPIWithJSONRefRanges/app.py` (:8001)
| Method | Path | Request | Response |
|---|---|---|---|
| POST | `/predict` (`:788`) | `BiomarkerRequest` (`:38-171`): `id, age, gender, height, weight` plus about 100 biomarker floats (kidney, CBC, hormones, liver, diabetes, lipids, thyroid, iron, vitamins, cardiac, inflammation such as `il6`, `allergy_panel`, ...). **Every field has a default.** | `{executive_summary:{top_priorities[], key_strengths[]}, system_analysis:{<system_key>: "Status: ... Explanation: ..."}, personalized_action_plan:{...}, interaction_alerts[]}`; 500 `{detail:"Prediction error: ..."}` |
| GET | `/docs`, `/openapi.json` | FastAPI default | n/a |

## Bio-age XGB — `Biological_Age_Prediction/main.py` (:8002)
| POST `/predict` (`:40`) | `{age:int>0, albumin_gL, creat_umol, glucose_mmol, lncrp (may be negative), lymph, mcv, rdw, alp, wbc}` (floats > 0) | 200 `{"Predicted Biological Age of Patient": float}`; 500 `{error}` |
|---|---|---|

## Bio-age v2 — `Biological_age/Modelapi.py` (:8003)
| Method | Path | Request | Response |
|---|---|---|---|
| GET | `/` | n/a | `{status}` |
| POST | `/predict` (`:57`) | `{albumin_gl, creatinine_umoll, glucose_mmoll, crp_mgdl, lymphocyte_percent, mcv_fl, rdw_percent, alkp_ul, wbc_10_9l, chronic_age}` (unbounded floats) | `{predicted_biological_age, status:"Success"}`, or **200** `{error}` |

## DocAva backend — `DocAva/apps/backend/server.js` (:3100)
| Method | Path | Request | Response | Line |
|---|---|---|---|---|
| GET | `/health` | n/a | `{status, timestamp}` | 73 |
| GET | `/voices` | n/a | `[]` | 77 |
| POST | `/tts` | `{message, userId}` | `{messages:[{text, facialExpression, animation, audio(base64), lipsync}], userMessage}` | 82 |
| POST | `/sts` | `{audio: base64, userId}` (body limit 50 MB) | same as `/tts`, with the transcript in `userMessage` | 140 |
| GET | `*` | n/a | `frontend/dist/index.html` | 206 |

Outbound from DocAva: `https://api.openai.com/v1/chat/completions` (`customAPI.mjs:202`), or `${CHAT_API_URL}/chat` (`:228`).

## DocAva frontend (:5173)
Routes `/login`, `/signup`, and a private route to the avatar session. It calls the backend `/tts` and `/sts` and uses Firebase Auth plus Firestore `users/{uid}`.

## Outbound third parties (PHI egress)
OpenAI (chat, insight, avatar), Google gTTS and Google Web Speech (chat TTS/STT), Firebase/Firestore (optional).
