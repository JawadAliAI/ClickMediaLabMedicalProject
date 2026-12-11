---
doc_id: biomarkers_nephrology
title: Biomarkers - Nephrology
source: medai/registry/BIOMARKER_REGISTRY.json
version: 0.1.0
licence: internal, derived from repository data (no third-party text)
---

# Biomarkers - Nephrology

Registry-derived summaries of biomarkers mapped to Nephrology. Reference ranges come from the repository registry and may differ from the range printed on a lab report; the report's own range takes precedence. None of these entries is a diagnosis.

## Urea (serum) [urea]

- Biomarker id: urea
- Also called: BUN (related, not identical), urea, Urea
- Canonical unit: mg/dL
- Reference range(s): 10.0-50.0 mg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:175)
- Specialties: Nephrology
- Associated conditions (association, not diagnosis): Kidney dysfunction
- Used by platform models: llm_insight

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

## Uric acid [uric_acid]

- Biomarker id: uric_acid
- Also called: UA, urate, uric_acid, Uric acid
- Canonical unit: mg/dL
- Reference range(s): 3.5-7.2 mg/dL (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:187); 2.5-6.2 mg/dL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:187); 2.0-5.0 mg/dL (sex: children, age 0-17; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:187)
- Specialties: Nephrology
- Associated conditions (association, not diagnosis): Gout / hyperuricemia
- Used by platform models: llm_insight

## Calcium (total, serum) [calcium]

- Biomarker id: calcium
- Also called: Ca, calcium
- Canonical unit: mg/dL
- Reference range(s): 8.6-10.3 mg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:193)
- Specialties: Nephrology, Endocrinology
- Associated conditions (association, not diagnosis): Hypercalcemia / hypocalcemia
- Used by platform models: llm_insight

## Phosphorus (serum) [phosphorus]

- Biomarker id: phosphorus
- Also called: P, PO4, phosphate, phosphorus
- Canonical unit: mg/dL
- Reference range(s): 2.5-4.5 mg/dL (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:197); 4.0-7.0 mg/dL (sex: children, age 0-17; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:197)
- Specialties: Nephrology, Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Sodium [sodium]

- Biomarker id: sodium
- Also called: Na, sodium, Sodium
- Canonical unit: mmol/L
- Reference range(s): 135.0-145.0 mmol/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:202)
- Specialties: Nephrology
- Associated conditions (association, not diagnosis): Hyponatremia / hypernatremia
- Used by platform models: llm_insight

## Potassium [potassium]

- Biomarker id: potassium
- Also called: K, potassium, Potassium
- Canonical unit: mmol/L
- Reference range(s): 3.5-5.3 mmol/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:206)
- Specialties: Nephrology
- Associated conditions (association, not diagnosis): Hypokalemia / hyperkalemia
- Used by platform models: llm_insight

## Chloride [chloride]

- Biomarker id: chloride
- Also called: Cl, chloride
- Canonical unit: mmol/L
- Reference range(s): 90.0-110.0 mmol/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:210)
- Specialties: Nephrology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Amylase [amylase]

- Biomarker id: amylase
- Also called: amylase
- Canonical unit: U/L
- Reference range(s): <= 90.0 U/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:214)
- Specialties: Nephrology, Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): Pancreatitis
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Placed in Kidney Function section in repo (pancreatic enzyme).

## Lipase [lipase]

- Biomarker id: lipase
- Also called: lipase
- Canonical unit: U/L
- Reference range(s): 10.0-60.0 U/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:218)
- Specialties: Nephrology, Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): Pancreatitis
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Placed in Kidney Function section in repo (pancreatic enzyme).

## Bicarbonate [bicarbonate]

- Biomarker id: bicarbonate
- Also called: HCO3, total CO2, bicarbonate
- Canonical unit: mmol/L
- Reference range(s): 22.0-29.0 mmol/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:222)
- Specialties: Nephrology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Estimated glomerular filtration rate [egfr]

- Biomarker id: egfr
- Also called: eGFR, egfr
- Canonical unit: mL/min/1.73m2
- Reference range(s): >= 60.0 mL/min/1.73m2 (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:226)
- Specialties: Nephrology
- Associated conditions (association, not diagnosis): Chronic kidney disease
- Used by platform models: llm_insight

## Serum osmolality [serum_osmolality]

- Biomarker id: serum_osmolality
- Also called: serum_osmolality
- Canonical unit: mmol/kg
- Reference range(s): 240.0-321.0 mmol/kg (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:230)
- Specialties: Nephrology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Range 240-321 mmol/kg is very wide; verify.

## Ionized calcium [ionized_calcium]

- Biomarker id: ionized_calcium
- Also called: iCa, ionized_calcium
- Canonical unit: mmol/L
- Reference range(s): 1.09-1.33 mmol/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:234)
- Specialties: Nephrology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

