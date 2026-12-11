# Model Audit (Workstream D)

Date: 2026-12-11. Scope: all repos (ProWellChatDoc, LLMSMedicalnsightAPIWithJSONRefRanges, Biological_Age_Prediction, Biological_age, DocAva, combined). Read-only; scripts and raw output in `scripts/`.

## 1. Inventory

| Artifact | Kind | Medical? |
|---|---|---|
| Biological_Age_Prediction/xgb_model_reg.pkl | XGBRegressor | yes - bio-age |
| Biological_age/model.pkl + scaler.pkl | sklearn LinearRegression + StandardScaler | yes - bio-age |
| DocAva/apps/backend/models/piper/*.onnx (4) | Piper TTS voices | no - speech |
| LLMSMedicalnsightAPIWithJSONRefRanges/app.py | OpenAI gpt-4o-mini prompt | LLM interpretation, not a predictive model |

No notebooks (.ipynb), no training CSV/XLSX, no metrics files exist in any repo. READMEs describe install/run only.
**No training data, metrics or validation evidence in repository** for either bio-age model.

There are no disease classifiers, risk-score models, or department-specific models (cardiology, nephrology, hepatology, diabetes, oncology, etc.) anywhere in the codebase.

## 2. bioage_xgb_v1 (port 8002)

- XGBRegressor, reg:squarederror, n_estimators=100, max_depth=10, reg_alpha=reg_lambda=1e-5, random_state=42, base intercept 47.53. Pickled with older xgboost (load warning).
- n_features_in_=10, order: `age, albumin_gL, creat_umol, glucose_mmol, lncrp, lymph, mcv, rdw, alp, wbc` (service builds a named DataFrame - order correct).
- Gain importance: **age 0.827**, rdw 0.073, glucose 0.035, creatinine 0.021, wbc 0.015, lymph 0.010, mcv 0.007, albumin 0.007, lncrp 0.003, alp 0.002.
- Split-threshold ranges (proxy for training ranges, `scripts/xgb_splits.txt`): age 21-85, glucose 1.8-11.9, **lncrp 0.01-1.54 (all positive)**.

## 3. bioage_linear_v2 (port 8003)

- LinearRegression on StandardScaler output. Scaler feature names: `Albumin_gL, Creatinine_umolL, Glucose_mmolL, CRP_mg_dL, Lymphocyte_percent, MCV_fL, RDW_percent, ALKP_U_L, WBC_10_9_L, ChronicAge`; service order (Modelapi.py:61-72) matches.
- n_samples_seen_=5000. Means/SD: albumin 40.3/5.2, creat 95.1/33.5, glucose 7.09/2.80, CRP 4.52/4.33, lymph 38.4/30.7, MCV 83.9/7.2, RDW 15.8/2.6, ALP 127/65, WBC 9.0/2.0, age 51.5/16.7.
- Raw-unit equation: `bioage = -82.51 + 0.772*age - 0.334*alb + 0.119*creat + 2.040*glu + 0.229*crp - 0.121*lymph + 0.393*mcv + 3.461*rdw + 0.036*alp + 0.779*wbc`.
- Inference on distributions: lymphocyte SD 30.7% and glucose mean 7.1 mmol/L are not typical of a general population (e.g. NHANES); CRP mean 4.5 labelled mg/dL would be ~45 mg/L, implausible as a population mean - more consistent with mg/L or synthetic data. Units of the training CRP are UNVERIFIED.

## 4. Sensitivity results (`scripts/sensitivity_output.txt`)

Baseline: healthy 50 y, albumin 44, creat 80, glucose 5.0, CRP 1 mg/L, lymph 30, MCV 90, RDW 13, ALP 70, WBC 6. Caller (combined/static/index.html:313-314) sends `crp_mgdl = mg/L/10`, `lncrp = ln(mg/L/10)`.

### Age sweep (all labs healthy)
| Age | Linear | XGB |
|---|---|---|
| 20 | 22.0 | 19.0 |
| 30 | 29.7 | 30.0 |
| 50 | 45.1 | 44.6 |
| 70 | 60.5 | 63.4 |
| 80 | 68.2 | 71.7 |
| 90 | 76.0 | 76.1 |

Chronological age dominates both models. XGB flattens beyond ~85 (age 120 -> 76.1; age 5 -> 19.0).

### Single-feature perturbation at age 50 (delta years)
| Feature | low -> lin / xgb | high -> lin / xgb |
|---|---|---|
| Albumin 35 / 50 g/L | +3.0 / +3.8 | -2.0 / -1.6 |
| Creatinine 50 / 150 | -3.6 / -2.7 | +8.4 / +4.1 |
| Glucose 4 / 11 mmol/L | -2.0 / -1.8 | +12.2 / +14.2 |
| CRP 0.3 / 30 mg/L | 0.0 / 0.0 | +0.7 / +2.1 |
| Lymph 15 / 45 % | +1.8 / +2.8 | -1.8 / -0.9 |
| MCV 80 / 100 | -3.9 / -2.4 | +3.9 / +4.0 |
| RDW 11.5 / 17 % | -5.2 / -5.7 | +13.8 / +8.3 |
| ALP 40 / 150 | -1.1 / -0.6 | +2.9 / +0.7 |
| WBC 3.5 / 12 | -1.9 / -0.9 | +4.7 / +3.7 |

Glucose and RDW are the strongest lab drivers; CRP is nearly inert.

### CRP unit test (true CRP 5 mg/L)
- Linear: 0.5 (mg/dL) -> 45.2; 5 (mg/L entered) -> 46.2; 50 -> 56.5. 10x error = ~1 y; small because slope is tiny.
- XGB: ln(0.5)=-0.69 -> 44.6; ln(5)=1.61 -> 46.9; lncrp=0 -> 44.6. Every typical ln(mg/dL) value (<0) falls below the lowest lncrp split (0.01), so **CRP has no effect in the current pipeline unless CRP > ~10 mg/L**. Training lncrp being all >=0 suggests the training variable was ln of mg/L (clipped) or ln(1+x) - inference, unverified. Effect of the convention: up to ~2-3 y.

### Extremes / unit errors
| Case | Linear | XGB |
|---|---|---|
| Very sick 50 y (alb 28, creat 300, glu 15, CRP 100, RDW 20...) | 147.4 | 72.5 |
| Glucose entered as mg/dL (90) | 218.5 | 59.3 |
| Albumin entered as g/dL (4.4) | 58.3 | 48.4 |
| Creatinine as mg/dL (0.9) | 35.7 | 40.7 |
| Near-zero values | -40.1 | 36.0 |
| Age -10 (linear accepts) | -1.2 | rejected by schema (gt=0) |

### Same patients, both models
| Patient | Chron | Linear | XGB | Diff |
|---|---|---|---|---|
| A healthy 35F | 35 | 26.6 | 26.1 | +0.5 |
| B average 55M | 55 | 52.3 | 53.6 | -1.3 |
| C diabetic 62 | 62 | 76.0 | 79.4 | -3.4 |
| D frail 78 | 78 | 98.9 | 95.8 | +3.1 |
| E fit 70 | 70 | 58.1 | 60.8 | -2.7 |

The two models agree within ~3.5 y inside normal ranges despite different scalers - consistent with a shared/similar label construction (inference). Both systematically predict below chronological age for healthy adults (~-5 y at 50, ~-10 y at 70), indicating a calibration offset relative to chronological age.

## 5. Levine PhenoAge comparison (inference)
Both feature sets are exactly the 9 Levine 2018 PhenoAge biomarkers + chronological age (albumin, creatinine, glucose, CRP (ln), lymphocyte %, MCV, RDW, ALP, WBC), in PhenoAge SI units (g/L, umol/L, mmol/L). Biological_age README title is "Phenoage API with all Levine Biomarkers". **Inference:** models were likely trained to reproduce PhenoAge (formula-generated labels, possibly on NHANES or synthetic rows). If so, (a) they add nothing over the published closed-form PhenoAge, which should be computed directly and deterministically; (b) PhenoAge uses ln(CRP mg/dL) — the XGB split range contradicts this, so the training transformation is uncertain. Not verified.

## 6. Bugs and risks (file:line)
1. Biological_age/Modelapi.py:15-21 - scaler load failure silently sets `scaler=None`; line 75-76 then predicts on unscaled inputs (garbage, no error).
2. Biological_age/Modelapi.py:85-86 - exceptions returned as HTTP 200 `{"error": ...}`.
3. Biological_age/Modelapi.py:36-45 - no validation (negative/zero/absurd values accepted); positional numpy array without feature names.
4. Biological_age/Modelapi.py:39 - field named `crp_mgdl` while scaler distribution suggests mg/L; unit unverified.
5. Biological_Age_Prediction/main.py:33 - lncrp documented as ln(mg/dL) but model splits only in [0.01,1.54]; CRP effectively ignored (see 4).
6. Biological_Age_Prediction/main.py:29-38 - only gt=0 checks, no upper bounds or unit checks; age `int` truncates.
7. Biological_Age_Prediction/main.py:22 - CORS `*`.
8. Both: pickles from older sklearn (1.7.1)/xgboost; requirements unpinned -> version skew; unsafe pickle loading.
9. Both: no extrapolation guard (XGB plateaus; linear unbounded), no prediction interval.
10. LLMSMedicalnsightAPIWithJSONRefRanges/app.py:38-44 and ~104 `Field(default=...)` - unmeasured labs are filled with defaults and interpreted as real results.
11. app.py:794-874 - few-shot templates are all "Status: Normal" with qualitative risk/prognosis claims ("very low probability of active malignancy", "low thrombotic risk", "excellent long-term cardiovascular prognosis"); no instruction prohibiting numeric risk, probabilities, or biological-age statements; comments refer to Gemini (stale).

## 7. LLM insight service classification
Type `llm_interpretation`. Outputs: executive summary (top 3 priorities, strengths), system-specific status/explanations per fixed panel keys, personalized action plan (nutrition, lifestyle, testing, consultation), interaction alerts. It is NOT a predictive model, has no validation, and its prompt invites risk statements. It must not be presented as a risk score or diagnosis; recommend constraining the prompt (no numbers not present in input, no probabilities, no bio-age), removing defaults, and clinician review.

## 8. Supportable vs not
**Supportable (with "unvalidated, wellness/research, non-diagnostic" labelling):** biological age estimate only, adults ~21-85, all 10 inputs present in SI units. Preferably via deterministic published PhenoAge formula, with ML models shown as secondary.

**NOT supportable (no model exists):** any disease classification or diagnosis; cardiovascular, diabetes, kidney, liver, cancer, thyroid, anaemia or other departmental risk scores; mortality prediction; paediatric bio-age; any numeric risk/probability from the LLM; treatment recommendations.
