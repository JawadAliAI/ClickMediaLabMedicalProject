---
doc_id: biomarkers_gastroenterology___hepatology
title: Biomarkers - Gastroenterology & Hepatology
source: medai/registry/BIOMARKER_REGISTRY.json
version: 0.1.0
licence: internal, derived from repository data (no third-party text)
---

# Biomarkers - Gastroenterology & Hepatology

Registry-derived summaries of biomarkers mapped to Gastroenterology & Hepatology. Reference ranges come from the repository registry and may differ from the range printed on a lab report; the report's own range takes precedence. None of these entries is a diagnosis.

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

## Total protein [total_protein]

- Biomarker id: total_protein
- Also called: TP, total_protein
- Canonical unit: g/dL
- Reference range(s): 6.6-8.8 g/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:319)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Alanine aminotransferase [alt]

- Biomarker id: alt
- Also called: ALT, SGPT, alt
- Canonical unit: U/L
- Reference range(s): 10.0-50.0 U/L (sex: male, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:323); 10.0-35.0 U/L (sex: female, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:323)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): Liver injury
- Used by platform models: llm_insight

## Aspartate aminotransferase [ast]

- Biomarker id: ast
- Also called: AST, SGOT, ast
- Canonical unit: U/L
- Reference range(s): <= 50.0 U/L (sex: male, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:328); <= 35.0 U/L (sex: female, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:328)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): Liver injury, Liver fibrosis
- Used by platform models: llm_insight

## Alkaline phosphatase [alp]

- Biomarker id: alp
- Also called: ALP, ALKP, alp, Alkaline phosphatase, ALKP_U_L, alkp_ul
- Canonical unit: U/L
- Reference range(s): 40.0-129.0 U/L (sex: male, age 19-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:333); 35.0-104.0 U/L (sex: female, age 17-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:333)
- Specialties: Gastroenterology & Hepatology, Endocrinology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Cholestatic liver disease, Bone disorders, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2

## Gamma-glutamyl transferase [ggt]

- Biomarker id: ggt
- Also called: GGT, ggt
- Canonical unit: U/L
- Reference range(s): 5.0-36.0 U/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:338)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): Cholestasis / alcohol-related liver injury
- Used by platform models: llm_insight

## Lactate dehydrogenase [ld]

- Biomarker id: ld
- Also called: LDH, LD, ld
- Canonical unit: U/L
- Reference range(s): 140.0-280.0 U/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:342)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Field 'ld' represents LDH.

## Globulin [globulin]

- Biomarker id: globulin
- Also called: globulin
- Canonical unit: g/dL
- Reference range(s): 2.5-3.5 g/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:346)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Albumin/globulin ratio [albumin_globulin_ratio]

- Biomarker id: albumin_globulin_ratio
- Also called: A/G, albumin_globulin_ratio
- Canonical unit: not recorded
- Reference range(s): 0.9-2.2  (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:350)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.

## Magnesium [magnesium]

- Biomarker id: magnesium
- Also called: Mg, magnesium
- Canonical unit: mg/dL
- Reference range(s): 1.7-2.4 mg/dL (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:354)
- Specialties: Gastroenterology & Hepatology, Clinical Nutrition & Toxicology, Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Placed in Liver Function schema section but prompt lists it under Mineral and Bone Health.

## Total bilirubin [total_bilirubin]

- Biomarker id: total_bilirubin
- Also called: TBIL, total_bilirubin, Total bilirubin
- Canonical unit: mg/dL
- Reference range(s): 0.1-1.1 mg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:358)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): Hyperbilirubinemia / jaundice
- Used by platform models: llm_insight

## Direct bilirubin [direct_bilirubin]

- Biomarker id: direct_bilirubin
- Also called: DBIL, conjugated bilirubin, direct_bilirubin
- Canonical unit: mg/dL
- Reference range(s): <= 0.6 mg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:362)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Indirect bilirubin [indirect_bilirubin]

- Biomarker id: indirect_bilirubin
- Also called: unconjugated bilirubin, indirect_bilirubin
- Canonical unit: mg/dL
- Reference range(s): 0.1-1.0 mg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:366)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Ammonia [ammonia]

- Biomarker id: ammonia
- Also called: NH3, ammonia
- Canonical unit: µg/dL
- Reference range(s): 15.0-50.0 µg/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:370)
- Specialties: Gastroenterology & Hepatology
- Associated conditions (association, not diagnosis): Hepatic encephalopathy
- Used by platform models: llm_insight

