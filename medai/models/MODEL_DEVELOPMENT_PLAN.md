# Model Development Plan (missing department models)

No labelled clinical datasets exist in the repository. Nothing below has been trained; no labels are fabricated. Every model requires a real, governed dataset with outcomes ascertained independently of the predictors.

## Cross-cutting requirements
- Data governance: IRB/ethics approval, DPA, de-identification, PHI controls.
- Unit harmonisation layer (SI canonical), LOINC mapping, plausibility ranges.
- Splits: patient-level, temporal hold-out; external validation on a different site/population.
- Metrics: discrimination (AUROC, AUPRC), calibration (slope, intercept, calibration plot, Brier), decision-curve net benefit, subgroup fairness (sex, age band, ethnicity).
- Reporting: TRIPOD+AI; PROBAST risk-of-bias review; model card; clinical sign-off before any user-facing display.
- Prefer established validated scores (implemented deterministically) before training new models.

## 0. Biological age (fix existing)
- Implement Levine PhenoAge closed-form (ln CRP mg/dL) as the reference.
- If ML retained: retrain on NHANES III/IV with documented PhenoAge or mortality labels; report MAE vs formula, correlation, mortality HR per year of age acceleration (Cox), external validation (e.g. UK Biobank). Add input range guards and prediction intervals.

## 1. Cardiology - 10-year ASCVD risk
- Start with validated PCE / SCORE2 / QRISK3 (deterministic) - requires BP, smoking, diabetes, treatment, lipids, which the platform does not currently collect.
- New model only if needed: cohort with adjudicated MI/stroke/CV death over 10 y (e.g. UK Biobank, MESA, local EHR). Features: age, sex, lipids, BP, HbA1c, eGFR, hs-CRP, smoking. Method: Cox / survival GBM. Metrics: C-index, calibration at 10 y. External: different cohort.

## 2. Diabetes / glycaemic
- Classification of current status is rule-based (ADA thresholds: FPG, HbA1c, OGTT) - no ML needed.
- Incident T2D risk: cohort with ≥5 y follow-up and confirmed diagnosis labels; features FPG, HbA1c, insulin/HOMA-IR, TG, HDL, BMI, age, family history. Survival model; compare against FINDRISC.

## 3. Nephrology - CKD progression
- Use CKD-EPI 2021 eGFR (deterministic) and KFRE (validated 2/5-y kidney failure risk; needs urine ACR - not collected).
- New model: EHR cohort with eGFR trajectories and KRT/ESKD outcomes; external validation required.

## 4. Hepatology - fibrosis
- FIB-4, APRI, NAFLD fibrosis score (deterministic; need AST, ALT, platelets, age, BMI).
- ML only with biopsy/elastography-labelled cohort; metrics AUROC for F≥2/F≥3 vs FIB-4 baseline.

## 5. Haematology - anaemia type
- Rule-based classification (Hb, MCV, RDW, ferritin, B12, folate) with clinician-reviewed decision table; ML only with labelled diagnoses from chart review.

## 6. Endocrine - thyroid
- Rule-based TSH/FT4/FT3 pattern interpretation with reference ranges; no ML justified without labelled cohort.

## 7. Oncology
- Tumour markers are not screening tools; **no cancer-probability model should be built from routine labs** without a large prospective cohort with registry-confirmed cancer outcomes and specialist oversight. Out of scope.

## 8. LLM interpretation guardrails (not a model build)
- Constrained prompt: no numbers absent from input, no probabilities/risk %/bio-age; cite reference range used; flag missing values instead of defaults.
- Evaluation set of clinician-annotated reports; measure factual error rate, hallucinated values, unsafe advice; human review before release.

## Rollout gates per model
1. Data access + ethics  2. Label definition signed off by clinician  3. Internal validation report  4. External validation  5. Clinical safety case (hazard log)  6. Regulatory assessment (SaMD/MDR/FDA)  7. Monitoring plan (drift, calibration).
