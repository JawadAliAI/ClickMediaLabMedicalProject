---
doc_id: biomarkers_immunology___rheumatology
title: Biomarkers - Immunology & Rheumatology
source: medai/registry/BIOMARKER_REGISTRY.json
version: 0.1.0
licence: internal, derived from repository data (no third-party text)
---

# Biomarkers - Immunology & Rheumatology

Registry-derived summaries of biomarkers mapped to Immunology & Rheumatology. Reference ranges come from the repository registry and may differ from the range printed on a lab report; the report's own range takes precedence. None of these entries is a diagnosis.

## Antinuclear antibodies [ana]

- Biomarker id: ana
- Also called: ANA, ana
- Canonical unit: titer
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): Systemic autoimmune disease (e.g. SLE)
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Float input but reference '<1:80' titer; not numerically comparable.

## Immunoglobulin E (total) [ige]

- Biomarker id: ige
- Also called: IgE, ige
- Canonical unit: IU/mL
- Reference range(s): 0.0-200.0 IU/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:562)
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): Allergic / atopic disease
- Used by platform models: llm_insight

## Immunoglobulin G [igg]

- Biomarker id: igg
- Also called: IgG, igg
- Canonical unit: g/L
- Reference range(s): 7.0-16.0 g/L (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:566)
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Anti-cyclic citrullinated peptide antibodies [anti_ccp]

- Biomarker id: anti_ccp
- Also called: anti-CCP, anti_ccp
- Canonical unit: U/mL
- Reference range(s): <= 17.0 U/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:570)
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): Rheumatoid arthritis
- Used by platform models: llm_insight

## Anti-double-stranded DNA antibodies [dsdna]

- Biomarker id: dsdna
- Also called: anti-dsDNA, dsdna
- Canonical unit: U/mL
- Reference range(s): 0.0-6.0 U/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:574)
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): Systemic lupus erythematosus
- Used by platform models: llm_insight

## Anti-SSA/SSB antibodies [ssa_ssb]

- Biomarker id: ssa_ssb
- Also called: SSA/SSB, Ro/La, ssa_ssb
- Canonical unit: U/mL
- Reference range(s): <= 5.0 U/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:578)
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): Sjogren syndrome / SLE
- Used by platform models: llm_insight

## Anti-RNP antibodies [rnp]

- Biomarker id: rnp
- Also called: RNP, rnp
- Canonical unit: AU/mL
- Reference range(s): <= 5.0 AU/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:582)
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): Mixed connective tissue disease
- Used by platform models: llm_insight

## Anti-Smith antibodies [sm_antibodies]

- Biomarker id: sm_antibodies
- Also called: anti-Sm, sm_antibodies
- Canonical unit: index
- Reference range(s): <= 0.5 index (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:586)
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): Systemic lupus erythematosus
- Used by platform models: llm_insight

## Anti-neutrophil cytoplasmic antibodies [anca]

- Biomarker id: anca
- Also called: ANCA, anca
- Canonical unit: titer
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): ANCA-associated vasculitis
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Schema description says IU/mL but ref unit is 'titer' with range '<1:20' (not numerically comparable to a float).

## Anti-extractable nuclear antigen antibodies [anti_ena]

- Biomarker id: anti_ena
- Also called: ENA, anti_ena
- Canonical unit: index
- Reference range(s): <= 0.5 index (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:594)
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Schema description says titer; ref unit is 'index'.

## Interleukin-6 [il6]

- Biomarker id: il6
- Also called: IL-6, il6
- Canonical unit: pg/mL
- Reference range(s): <= 7.0 pg/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:598)
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): Systemic inflammation
- Used by platform models: llm_insight

## Comprehensive allergy profile [allergy_panel]

- Biomarker id: allergy_panel
- Also called: specific IgE / food IgG panel, allergy_panel
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Not a single biomarker; float input for a multi-allergen panel; reference 'lab-specific'.

## Immunoglobulin A [iga]

- Biomarker id: iga
- Also called: IgA
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Immunoglobulin M [igm]

- Biomarker id: igm
- Also called: IgM
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Complement C3 [complement_c3]

- Biomarker id: complement_c3
- Also called: C3, Complement C3
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Complement C4 [complement_c4]

- Biomarker id: complement_c4
- Also called: C4
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Lymphocyte subsets [lymphocyte_subsets]

- Biomarker id: lymphocyte_subsets
- Also called: lymphocyte subsets (if tested), lymphocyte subsets
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Immunology & Rheumatology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

