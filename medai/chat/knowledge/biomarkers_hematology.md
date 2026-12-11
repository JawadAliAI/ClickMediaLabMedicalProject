---
doc_id: biomarkers_hematology
title: Biomarkers - Hematology
source: medai/registry/BIOMARKER_REGISTRY.json
version: 0.1.0
licence: internal, derived from repository data (no third-party text)
---

# Biomarkers - Hematology

Registry-derived summaries of biomarkers mapped to Hematology. Reference ranges come from the repository registry and may differ from the range printed on a lab report; the report's own range takes precedence. None of these entries is a diagnosis.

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

## Hemoglobin [hemoglobin]

- Biomarker id: hemoglobin
- Also called: Hb, Hgb, hemoglobin, Hemoglobin
- Canonical unit: g/dL
- Reference range(s): 14.0-18.0 g/dL (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:242); 12.0-15.0 g/dL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:242)
- Specialties: Hematology
- Associated conditions (association, not diagnosis): Anemia
- Used by platform models: llm_insight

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

## Serum iron [iron]

- Biomarker id: iron
- Also called: Fe, iron, Iron
- Canonical unit: ug/dL
- Reference range(s): 65.0-175.0 ug/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:404)
- Specialties: Hematology
- Associated conditions (association, not diagnosis): Iron deficiency / overload
- Used by platform models: llm_insight

## Total iron-binding capacity [tibc]

- Biomarker id: tibc
- Also called: TIBC, tibc
- Canonical unit: ug/dL
- Reference range(s): 250.0-400.0 ug/dL (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:408)
- Specialties: Hematology
- Associated conditions (association, not diagnosis): Iron deficiency
- Used by platform models: llm_insight

## Transferrin [transferrin]

- Biomarker id: transferrin
- Also called: transferrin
- Canonical unit: mg/dL
- Reference range(s): 174.0-364.0 mg/dL (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:412)
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Hematocrit [hematocrit]

- Biomarker id: hematocrit
- Also called: Hct, Hematocrit
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Red blood cell count [rbc_count]

- Biomarker id: rbc_count
- Also called: RBC, RBC count
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Mean corpuscular hemoglobin [mch]

- Biomarker id: mch
- Also called: MCH
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Mean corpuscular hemoglobin concentration [mchc]

- Biomarker id: mchc
- Also called: MCHC
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Platelet count [platelet_count]

- Biomarker id: platelet_count
- Also called: PLT, Platelet count
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): Liver fibrosis
- Used by platform models: none
- Registry flag: needs medical validation.

## Neutrophils [neutrophils]

- Biomarker id: neutrophils
- Also called: Neutrophils
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Monocytes [monocytes]

- Biomarker id: monocytes
- Also called: Monocytes
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Eosinophils [eosinophils]

- Biomarker id: eosinophils
- Also called: Eosinophils
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Basophils [basophils]

- Biomarker id: basophils
- Also called: Basophils
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Transferrin saturation [transferrin_saturation]

- Biomarker id: transferrin_saturation
- Also called: TSAT, Transferrin Saturation
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): Iron overload / deficiency
- Used by platform models: none
- Registry flag: needs medical validation.

## Ferritin [ferritin]

- Biomarker id: ferritin
- Also called: Ferritin
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): Iron deficiency / overload
- Used by platform models: none
- Registry flag: needs medical validation.

## Soluble transferrin receptor [soluble_transferrin_receptor]

- Biomarker id: soluble_transferrin_receptor
- Also called: sTfR, Soluble Transferrin Receptor
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Hematology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

