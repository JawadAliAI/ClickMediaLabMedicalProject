# Open questions (CORE)

## Q1. CRP unit convention for the bio-age ML models (UNRESOLVED)
- Shipping behaviour (kept as default): `bioage_xgb.lncrp = ln(hs-CRP mg/L / 10)`, which is ln(mg/dL). `bioage_v2.crp_mgdl = hs-CRP mg/L / 10`.
- Evidence against it: every XGB `lncrp` split lies in [0.01, 1.54] (MODEL_AUDIT.md section 4, scripts/xgb_splits.txt). Typical ln(mg/dL) values are below 0, so CRP is effectively ignored unless CRP is above about 10 mg/L. The v2 scaler's CRP mean is 4.52 and its SD is 4.33, which looks more like mg/L or synthetic data.
- The published Levine 2018 PhenoAge uses ln(CRP in **mg/dL**) (Table 1). Our closed-form `phenoage_levine_2018` follows the publication.
- Configurable in `medai/config/assessments.json` → `model_transforms.<model>.features[].divide_by` (10 = mg/dL, 1 = mg/L). Edit `build_config.py` and re-run.
- Every bio-age ML result carries the warning "CRP unit convention unverified".
- Needed: the training data or training script for both models, or confirmation from their authors.

## Q2. Age eligibility for PhenoAge
Set to 20–85. NHANES III derivation used adults aged 20 and over; the upper bound is a conservative choice. Needs clinical review.

## Q3. Reference ranges
Registry ranges come from repository code and are unreviewed. Many markers have no unit or range (platelets, ferritin, heavy metals, etc.), so those values are shown with flag `unknown`.

## Q4. Plausibility bounds
The bounds in `build_config.py` (PLAUS) are intentionally wide. They catch unit and entry errors and are not clinical limits. They need clinical review.

## Q5. FIB-4 / other scores not offered
FIB-4 needs a platelet count, which has no unit in the registry. ASCVD/PREVENT needs BP and smoking status, which are not captured, so it is shown as `unsupported`.
