---
doc_id: biomarkers_endocrinology
title: Biomarkers - Endocrinology
source: medai/registry/BIOMARKER_REGISTRY.json
version: 0.1.0
licence: internal, derived from repository data (no third-party text)
---

# Biomarkers - Endocrinology

Registry-derived summaries of biomarkers mapped to Endocrinology. Reference ranges come from the repository registry and may differ from the range printed on a lab report; the report's own range takes precedence. None of these entries is a diagnosis.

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

## Hemoglobin A1c [hb1ac]

- Biomarker id: hb1ac
- Also called: HbA1c, glycated hemoglobin, hb1ac
- Canonical unit: %
- Reference range(s): 4.0-5.6 % (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:263)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Diabetes mellitus, Prediabetes
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Field name 'hb1ac' is a misspelling of HbA1c.

## Insulin (fasting) [insulin]

- Biomarker id: insulin
- Also called: insulin, Insulin
- Canonical unit: uIU/mL
- Reference range(s): <= 17.0 uIU/mL (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:267); 1.0-17.5 uIU/mL (sex: children, age 0-17; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:267)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Insulin resistance
- Used by platform models: llm_insight

## C-peptide [c_peptide]

- Biomarker id: c_peptide
- Also called: c_peptide
- Canonical unit: ng/mL
- Reference range(s): 0.78-5.19 ng/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:272)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Diabetes mellitus (beta-cell function)
- Used by platform models: llm_insight

## HOMA-IR [homa_ir]

- Biomarker id: homa_ir
- Also called: HOMA-IR, homeostatic model assessment of insulin resistance, homa_ir
- Canonical unit: index
- Reference range(s): <= 2.0 index (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:276)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Insulin resistance
- Used by platform models: llm_insight

## Alkaline phosphatase [alp]

- Biomarker id: alp
- Also called: ALP, ALKP, alp, Alkaline phosphatase, ALKP_U_L, alkp_ul
- Canonical unit: U/L
- Reference range(s): 40.0-129.0 U/L (sex: male, age 19-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:333); 35.0-104.0 U/L (sex: female, age 17-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:333)
- Specialties: Gastroenterology & Hepatology, Endocrinology, Preventive & Longevity Medicine
- Associated conditions (association, not diagnosis): Cholestatic liver disease, Bone disorders, Biological aging (PhenoAge-style)
- Used by platform models: llm_insight, bioage_xgb, bioage_v2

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

## Vitamin D (25-OH) [vitamin_d]

- Biomarker id: vitamin_d
- Also called: 25(OH)D, vitamin_d, Vitamin D
- Canonical unit: ng/mL
- Reference range(s): 30.0-150.0 ng/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:416)
- Specialties: Clinical Nutrition, Endocrinology
- Associated conditions (association, not diagnosis): Vitamin D deficiency
- Used by platform models: llm_insight

## Total testosterone [total_testosterone]

- Biomarker id: total_testosterone
- Also called: TT, total_testosterone
- Canonical unit: ng/dL
- Reference range(s): 240.0-870.0 ng/dL (sex: male, age 21-49; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:424); 221.0-715.0 ng/dL (sex: male, age 50-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:424); 14.0-53.0 ng/dL (sex: female, age 21-49; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:424); 12.0-36.0 ng/dL (sex: female, age 50-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:424)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Hypogonadism (male)
- Used by platform models: llm_insight

## Free testosterone [free_testosterone]

- Biomarker id: free_testosterone
- Also called: FT, free_testosterone
- Canonical unit: pg/mL
- Reference range(s): 8.0-34.0 pg/mL (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:431); <= 4.4 pg/mL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:431)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Estradiol [estrogen]

- Biomarker id: estrogen
- Also called: E2, estrogen
- Canonical unit: pg/mL
- Reference range(s): 30.0-400.0 pg/mL (sex: female, age 18-50; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:436); 0.0-30.0 pg/mL (sex: female, age 50-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:436)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Field 'estrogen' described as Estrogen / Estradiol; ranges female-only.

## Progesterone [progesterone]

- Biomarker id: progesterone
- Also called: progesterone
- Canonical unit: ng/mL
- Reference range(s): 0.0-1.0 ng/mL (sex: female, age 18-50; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:441); 5.0-20.0 ng/mL (sex: female, age 18-50; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:441); 0.09-0.78 ng/mL (sex: female, age 50-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:441)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight
- Registry flag: needs medical validation.
- Registry note: Female-only, phase-specific ranges; no male range.

## DHEA-sulfate [dhea_s]

- Biomarker id: dhea_s
- Also called: DHEA-S, dhea_s
- Canonical unit: ug/dL
- Reference range(s): 65.1-368.0 ug/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:447)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Sex hormone-binding globulin [shbg]

- Biomarker id: shbg
- Also called: SHBG, shbg
- Canonical unit: nmol/L
- Reference range(s): 11.0-78.0 nmol/L (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:451)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Luteinizing hormone [lh]

- Biomarker id: lh
- Also called: LH, lh
- Canonical unit: mIU/mL
- Reference range(s): 2.1-11.2 mIU/mL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:455); 20.0-95.0 mIU/mL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:455); 1.2-11.2 mIU/mL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:455); 10.0-60.0 mIU/mL (sex: female, age 51-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:455); 1.1-10.0 mIU/mL (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:455)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Gonadal / pituitary disorders
- Used by platform models: llm_insight

## Follicle-stimulating hormone [fsh]

- Biomarker id: fsh
- Also called: FSH, fsh
- Canonical unit: mIU/mL
- Reference range(s): 2.5-10.2 mIU/mL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:463); 3.4-33.4 mIU/mL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:463); 1.5-9.1 mIU/mL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:463); 16.0-120.0 mIU/mL (sex: female, age 51-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:463); 1.0-9.3 mIU/mL (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:463)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Menopause / gonadal failure
- Used by platform models: llm_insight

## Thyroid-stimulating hormone [tsh]

- Biomarker id: tsh
- Also called: TSH, tsh
- Canonical unit: uIU/mL
- Reference range(s): 0.4-4.5 uIU/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:471)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Hypothyroidism / hyperthyroidism
- Used by platform models: llm_insight

## Free T3 [free_t3]

- Biomarker id: free_t3
- Also called: FT3, free_t3
- Canonical unit: pg/mL
- Reference range(s): 2.0-4.2 pg/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:475)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Hyperthyroidism
- Used by platform models: llm_insight

## Free T4 [free_t4]

- Biomarker id: free_t4
- Also called: FT4, free_t4
- Canonical unit: ng/dL
- Reference range(s): 0.9-1.75 ng/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:479)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Hypothyroidism / hyperthyroidism
- Used by platform models: llm_insight

## Total T3 [total_t3]

- Biomarker id: total_t3
- Also called: TT3, total_t3
- Canonical unit: ng/mL
- Reference range(s): 0.7-2.07 ng/mL (sex: all, age 20-50; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:483); 0.35-1.93 ng/mL (sex: all, age 50-90; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:483)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Total T4 [total_t4]

- Biomarker id: total_t4
- Also called: TT4, total_t4
- Canonical unit: ug/dL
- Reference range(s): 4.87-11.72 ug/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:488)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Reverse T3 [reverse_t3]

- Biomarker id: reverse_t3
- Also called: rT3, reverse_t3
- Canonical unit: ng/dL
- Reference range(s): 9.0-24.0 ng/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:492)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Thyroid peroxidase antibodies [tpo_ab]

- Biomarker id: tpo_ab
- Also called: TPO Ab, anti-TPO, tpo_ab
- Canonical unit: IU/mL
- Reference range(s): 0.0-5.61 IU/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:496)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Autoimmune thyroiditis
- Used by platform models: llm_insight

## Thyroglobulin antibodies [tg_ab]

- Biomarker id: tg_ab
- Also called: TG Ab, anti-Tg, tg_ab
- Canonical unit: IU/mL
- Reference range(s): <= 115.0 IU/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:500)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Autoimmune thyroiditis
- Used by platform models: llm_insight

## Cortisol [cortisol]

- Biomarker id: cortisol
- Also called: morning cortisol, cortisol
- Canonical unit: ug/dL
- Reference range(s): 5.9-19.9 ug/dL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:504)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Adrenal insufficiency / Cushing syndrome
- Used by platform models: llm_insight

## Adrenocorticotropic hormone [acth]

- Biomarker id: acth
- Also called: ACTH, acth
- Canonical unit: pg/mL
- Reference range(s): 7.2-63.3 pg/mL (sex: all, age 0-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:508)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Adrenal / pituitary disorders
- Used by platform models: llm_insight

## Insulin-like growth factor 1 [igf1]

- Biomarker id: igf1
- Also called: IGF-1, igf1
- Canonical unit: ng/mL
- Reference range(s): 75.0-850.0 ng/mL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:512); 80.0-900.0 ng/mL (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:512)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Leptin [leptin]

- Biomarker id: leptin
- Also called: leptin
- Canonical unit: ng/mL
- Reference range(s): 0.5-15.0 ng/mL (sex: male, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:517); 2.0-20.0 ng/mL (sex: female, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:517)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Adiponectin [adiponectin]

- Biomarker id: adiponectin
- Also called: adiponectin
- Canonical unit: µg/mL
- Reference range(s): 2.5-6.0 µg/mL (sex: all, age 18-120; repo source LLMSMedicalnsightAPIWithJSONRefRanges/app.py:522)
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: llm_insight

## Prolactin [prolactin]

- Biomarker id: prolactin
- Also called: PRL, Prolactin
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Parathyroid hormone [pth]

- Biomarker id: pth
- Also called: PTH
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): Hyperparathyroidism
- Used by platform models: none
- Registry flag: needs medical validation.

## Aldosterone [aldosterone]

- Biomarker id: aldosterone
- Also called: Aldosterone
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Catecholamines [catecholamines]

- Biomarker id: catecholamines
- Also called: Catecholamines
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

## Metanephrines [metanephrines]

- Biomarker id: metanephrines
- Also called: written 'Metonephrines' in prompt (typo), Metonephrines
- Canonical unit: not recorded
- Reference range(s): no reference range recorded in the repository registry
- Specialties: Endocrinology
- Associated conditions (association, not diagnosis): none recorded
- Used by platform models: none
- Registry flag: needs medical validation.

