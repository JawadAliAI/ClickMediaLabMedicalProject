---
doc_id: model_cards
title: Platform model cards and limitations
source: medai/models/MODEL_REGISTRY.json + MODEL_AUDIT.md
version: wave-1
licence: internal, derived from repository data (no third-party text)
---

# Platform model cards and limitations

## Biological Age XGBoost Regressor (Biological_Age_Prediction) [bioage_xgb_v1]

- Type: ml_regressor
- Target: biological / phenotypic age in years (label definition undocumented)
- Validation status: unvalidated - no training data, metrics or validation evidence in repository
- Limitations:
  - Chronological age carries 82.7% of feature importance (gain)
  - Flat extrapolation outside training range (age >85 predicted ~76; age 5 predicted 19)
  - CRP input below all lncrp splits for typical values when sent as ln(mg/dL) - CRP effectively ignored unless CRP > ~10 mg/L
  - No uncertainty / prediction interval
  - Pickle version skew (xgboost) - re-export with save_model recommended
  - No upper-bound validation; unit errors silently produce plausible-looking ages
- Not to be used for: diagnosis, disease risk classification, mortality prediction, paediatric use (<21), age >85, treatment decisions

## Biological Age Linear Regression + StandardScaler (Biological_age) [bioage_linear_v2]

- Type: ml_regressor
- Target: biological age in years (label definition undocumented)
- Validation status: unvalidated - no training data, metrics or validation evidence in repository
- Limitations:
  - Linear: unbounded outputs (sick 50y -> 147 y; glucose entered in mg/dL -> 218 y; negative ages possible)
  - Chronological age largest coefficient (0.77 y/y); RDW 3.5 y per %, glucose 2.0 y per mmol/L
  - Silent fallback to unscaled inputs if scaler fails (Modelapi.py:19-21)
  - Errors returned as HTTP 200 {error} (Modelapi.py:85-86)
  - No input range/unit validation; accepts negative age
  - sklearn version skew
- Not to be used for: diagnosis, disease risk classification, mortality prediction, paediatric use, treatment decisions

## LLM Medical Insight Generator (gpt-4o-mini) [lab_insight_llm]

- Type: llm_interpretation
- Target: None
- Validation status: not a predictive model; no clinical evaluation of outputs
- Limitations:
  - Not a predictive or validated model; output is generated text
  - Prompt few-shot examples are all 'Status: Normal' with risk language ('very low risk', 'very low probability of active malignancy', 'excellent prognosis') - anchoring and unsupported risk claims
  - No instruction forbidding numeric risk scores, probabilities or biological-age claims
  - Default values fabricate inputs for unmeasured labs
  - Non-deterministic; regex parsing can silently drop sections
- Not to be used for: risk scores, diagnosis, biological age, probability of disease, treatment decisions

## Piper TTS voices (amy-medium, danny-low, kathleen-low, ryan-medium) [piper_tts_voices]

- Type: speech
- Target: None
- Validation status: not medical
- Limitations:
  - Not a medical model
- Not to be used for: any clinical inference

