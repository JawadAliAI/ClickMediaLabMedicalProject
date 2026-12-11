---
doc_id: biomarkers_cardiology
title: Biomarkers - Cardiology
source: medai/registry/BIOMARKER_REGISTRY.json
version: 0.1.0
licence: internal, derived from repository data (no third-party text)
---

# Biomarkers - Cardiology

Registry-derived summaries of biomarkers mapped to Cardiology. Reference ranges come from the repository registry and may differ from the range printed on a lab report; the report's own range takes precedence. None of these entries is a diagnosis.

## Total cholesterol [total_cholesterol]

- Biomarker id: total_cholesterol
- Also called: TC, total_cholesterol, Total cholesterol, cholesterol_issue (qualitative risk flag)
- Canonical unit: mg/dL
- Reference range(s): <= 200.0 mg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:280)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): Dyslipidemia, Atherosclerotic cardiovascular disease risk
- Used by platform models: llm_insight

## LDL cholesterol [ldl]

- Biomarker id: ldl
- Also called: LDL-C, ldl, LDL
- Canonical unit: mg/dL
- Reference range(s): <= 100.0 mg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:284)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): Dyslipidemia, Atherosclerotic cardiovascular disease risk
- Used by platform models: llm_insight

## HDL cholesterol [hdl]

- Biomarker id: hdl
- Also called: HDL-C, HDL direct, hdl, HDL
- Canonical unit: mg/dL
- Reference range(s): >= 44.0 mg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:288)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): Dyslipidemia, Atherosclerotic cardiovascular disease risk
- Used by platform models: llm_insight

## Total cholesterol/HDL ratio [cholesterol_hdl_ratio]

- Biomarker id: cholesterol_hdl_ratio
- Also called: TC/HDL, cholesterol_hdl_ratio
- Canonical unit: not recorded
- Reference range(s): 2.0-5.0  (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:292)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.

## Triglycerides [triglycerides]

- Biomarker id: triglycerides
- Also called: TG, triglycerides, Triglycerides
- Canonical unit: mg/dL
- Reference range(s): <= 150.0 mg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:296)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): Hypertriglyceridemia
- Used by platform models: llm_insight

## Apolipoprotein A-1 [apo_a1]

- Biomarker id: apo_a1
- Also called: ApoA1, apo_a1
- Canonical unit: umol/L
- Reference range(s): 37.1-72.1 umol/L (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:300); 38.6-80.3 umol/L (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:300)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Unit umol/L is unusual for ApoA1 (commonly mg/dL or g/L); default 60 and range 37.1-72.1 umol/L - verify.

## Apolipoprotein B [apo_b]

- Biomarker id: apo_b
- Also called: ApoB, apo_b
- Canonical unit: mg/dL
- Reference range(s): 80.0-155.0 mg/dL (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:305); 75.0-150.0 mg/dL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:305)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): Atherosclerotic cardiovascular disease risk
- Used by platform models: llm_insight

## ApoB/ApoA-1 ratio [apo_ratio]

- Biomarker id: apo_ratio
- Also called: apo_ratio
- Canonical unit: not recorded
- Reference range(s): 0.3-1.0  (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:310)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.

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

## Creatine kinase [ck]

- Biomarker id: ck
- Also called: CK, CPK, ck
- Canonical unit: U/L
- Reference range(s): 39.0-308.0 U/L (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:378); 26.0-192.0 U/L (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:378)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): Muscle injury
- Used by platform models: llm_insight

## Creatine kinase-MB [ck_mb]

- Biomarker id: ck_mb
- Also called: CK-MB, ck_mb
- Canonical unit: ng/mL
- Reference range(s): 0.0-7.2 ng/mL (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:383)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): Myocardial injury
- Used by platform models: llm_insight

## Homocysteine [homocysteine]

- Biomarker id: homocysteine
- Also called: Hcy, homocysteine, Homocysteine
- Canonical unit: umol/L
- Reference range(s): <= 15.0 umol/L (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:387)
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): Cardiovascular risk
- Used by platform models: llm_insight

## Non-HDL cholesterol [non_hdl_cholesterol]

- Biomarker id: non_hdl_cholesterol
- Also called: non-HDL-C, Non-HDL Cholesterol
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## NT-proBNP [nt_probnp]

- Biomarker id: nt_probnp
- Also called: NT-proBNP
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Cardiology
- Associated conditions (association, not diagnosis): Heart failure
- Used by platform models: none
- Registry flag: needs medical validation.

