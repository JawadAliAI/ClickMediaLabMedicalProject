---
doc_id: biomarkers_preventive___longevity_medicine
title: Biomarkers - Preventive & Longevity Medicine
source: medai/registry/BIOMARKER_REGISTRY.json
version: 0.1.0
licence: internal, derived from repository data (no third-party text)
---

# Biomarkers - Preventive & Longevity Medicine

Registry-derived summaries of biomarkers mapped to Preventive & Longevity Medicine. Reference ranges come from the repository registry and may differ from the range printed on a lab report; the report's own range takes precedence. None of these entries is a diagnosis.

## Creatinine (serum) [creatinine]

- Biomarker id: creatinine
- Also called: Cr, creat, creatinine, Creatinine, creat_umol, Creatinine_umolL, creatinine_umoll
- Canonical unit: mg/dL
- Reference range(s): 0.7-1.2 mg/dL (sex: male, age 18-60; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:179); 0.5-0.9 mg/dL (sex: female, age 18-60; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:179); 0.9-1.3 mg/dL (sex: male, age 60-90; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:179); 0.6-1.2 mg/dL (sex: female, age 60-90; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:179); 0.3-0.7 mg/dL (sex: children, age 0-17; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:179)
- Specialties: Nephrology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Chronic kidney disease, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2
- Registry flag: needs medical validation.
- Registry note: Insight mg/dL; both bioage models umol/L. Pediatric 'children' stratum unreachable via get_reference (gender filter).

## White blood cell count [wbc]

- Biomarker id: wbc
- Also called: WBC, leukocyte count, wbc, WBC_10_9_L, wbc_10_9l
- Canonical unit: 10^3/uL
- Reference range(s): 4.0-11.0 10^3/uL (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:238)
- Specialties: Hematology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Infection / inflammation, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2
- Registry flag: needs medical validation.
- Registry note: Insight 10^3/uL; bioage_v2 10^9/L (numerically equal).

## Mean corpuscular volume [mcv]

- Biomarker id: mcv
- Also called: MCV, mcv, MCV_fL, mcv_fl
- Canonical unit: fL
- Reference range(s): 80.0-100.0 fL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:247)
- Specialties: Hematology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Anemia (micro/macrocytic classification), Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2

## Red cell distribution width [rdw]

- Biomarker id: rdw
- Also called: RDW, rdw, RDW_percent, rdw_percent
- Canonical unit: %
- Reference range(s): 11.5-14.5 % (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:251)
- Specialties: Hematology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Anemia, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2

## Lymphocytes (%) [lymphocytes]

- Biomarker id: lymphocytes
- Also called: LYM%, lymphocyte percentage, lymphocytes, Lymphocytes, lymph, Lymphocyte_percent, lymphocyte_percent
- Canonical unit: %
- Reference range(s): 20.0-40.0 % (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:255)
- Specialties: Hematology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Immune status, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2
- Registry flag: needs medical validation.
- Registry note: bioage_v2 scaler Lymphocyte_percent mean 38.35, SD 30.71 - SD unusually large for a percentage; training data units should be checked.

## Fasting plasma glucose [fasting_blood_sugar]

- Biomarker id: fasting_blood_sugar
- Also called: FBS, FPG, fasting glucose, glucose, fasting_blood_sugar, Fasting glucose, glucose_mmol, Glucose_mmolL, glucose_mmoll
- Canonical unit: mg/dL
- Reference range(s): <= 92.0 mg/dL (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:259)
- Specialties: Endocrinology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Diabetes mellitus, Prediabetes, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2
- Registry flag: needs medical validation.
- Registry note: Insight field is fasting glucose in mg/dL; models use glucose mmol/L (not explicitly 'fasting'). bioage_v2 scaler mean 7.09 mmol/L.

## Albumin (serum) [albumin]

- Biomarker id: albumin
- Also called: ALB, albumin, Albumin, albumin_gL, Albumin_gL, albumin_gl
- Canonical unit: g/dL
- Reference range(s): 3.5-5.2 g/dL (sex: all, age 18-60; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:314); 2.9-4.6 g/dL (sex: all, age 60-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:314)
- Specialties: Gastroenterology & Hepatology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Liver disease, Malnutrition, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2
- Registry flag: needs medical validation.
- Registry note: Insight g/dL (age-stratified range); both bioage models g/L.

## Alkaline phosphatase [alp]

- Biomarker id: alp
- Also called: ALP, ALKP, alp, Alkaline phosphatase, ALKP_U_L, alkp_ul
- Canonical unit: U/L
- Reference range(s): 40.0-129.0 U/L (sex: male, age 19-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:333); 35.0-104.0 U/L (sex: female, age 17-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:333)
- Specialties: Gastroenterology & Hepatology, Endocrinology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Cholestatic liver disease, Bone disorders, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2

## C-reactive protein (high-sensitivity) [hs_crp]

- Biomarker id: hs_crp
- Also called: hs-CRP, CRP, C-reactive protein, hs_crp, lncrp, CRP_mg_dL, crp_mgdl
- Canonical unit: mg/L
- Reference range(s): <= 3.0 mg/L (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:374)
- Specialties: Cardiology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Systemic inflammation, Cardiovascular risk, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2
- Registry flag: needs medical validation.
- Registry note: Insight API/UI use hs-CRP mg/L; bioage_v2 expects CRP mg/dL; bioage_xgb expects ln(CRP mg/dL) per field description. bioage_v2 scaler mean for CRP_mg_dL = 4.52 (SD 4.33): implausibly high if truly mg/dL (would be ~45 mg/L population mean) -> training data may actually be mg/L; UI /10 conversion may be wrong.

## Chronological age (covariate) [chronological_age]

- Biomarker id: chronological_age
- Also called: age, chronic_age, ChronicAge
- Canonical unit: years (int)
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Biological aging
- Used by platform models: bioage_xgb, bioage_v2
- Registry flag: needs medical validation.
- Registry note: Covariate, not a biomarker. bioage_xgb types it int.

