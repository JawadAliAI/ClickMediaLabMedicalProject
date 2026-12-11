# Biomarker Inventory Summary (Workstream A)

Generated from repository sources only (read-only extraction). Regenerable by the extraction script (AST-parsed `BiomarkerRequest` + `ref` dict, pickle feature names, UI field arrays).

## Sources scanned
| Source | What it defines |
|---|---|
| `LLMSMedicalnsightAPIWithJSONRefRanges/app.py:38-171` | `BiomarkerRequest` — 99 biomarker fields + 5 demographic fields (id, age, gender, height, weight) |
| `LLMSMedicalnsightAPIWithJSONRefRanges/app.py:174-605` | `ref` dict — reference ranges for the same 99 keys (1:1 with schema) with sex/age strata |
| `LLMSMedicalnsightAPIWithJSONRefRanges/app.py:676-692, 814-857` | 15 `SYSTEM_TEST_KEYS` sections + system prompt naming additional markers |
| `Biological_Age_Prediction/main.py` + `xgb_model_reg.pkl` | XGBRegressor, 10 features (`feature_names_in_` read from pickle) |
| `Biological_age/Modelapi.py` + `model.pkl` + `scaler.pkl` | LinearRegression + StandardScaler, 10 features (names from scaler) |
| `combined/static/index.html:268-278` | Demo form: 9 required (CORE) + 21 optional (EXTRA) = 30 fields |
| `ProWellChatDoc/app.py` | No structured biomarkers; free-form `lab_test_results: dict` (l.84) and qualitative `cholesterol_issue` / `blood_pressure_issue` / `diabetes_status` flags (l.284-289) |
| `DocAva/` | No biomarker definitions found |

## Counts (biomarkers; chronological age counted separately as a covariate)
| Metric | Count |
|---|---|
| Total unique biomarkers | **136** |
| — defined as schema fields with ranges (llm_insight) | 99 |
| — named only in LLM prompt text (no field, unit, or range) | 37 |
| Used by at least one model | 99 (all via llm_insight) |
| Used by bio-age models | 9 (+ chronological age = 10 features each) |
| Not used by any model (prompt-only) | 37 |
| Duplicated across services (defined separately in more than one service) | 9 (the bio-age markers, defined 3x under different names and units) |
| In demo UI | 30 |
| Missing unit | 41 (37 prompt-only + 4 dimensionless ratios/panel: cholesterol_hdl_ratio, apo_ratio, albumin_globulin_ratio, allergy_panel) |
| Missing reference range | 37 (all prompt-only) |
| Flagged needs_medical_validation | 61 |
| In more than one specialty | 15 |
| Model-mapping rows / department rows / disease rows | 119 / 284 / 94 |

Prompt-only markers: hematocrit, rbc_count, mch, mchc, platelet_count, neutrophils, monocytes, eosinophils, basophils, prolactin, non_hdl_cholesterol, nt_probnp, manganese, lead, mercury, cadmium, arsenic, transferrin_saturation, ferritin, soluble_transferrin_receptor, pth, folate, vitamin_b6, vitamin_c, vitamin_a, vitamin_e, vitamin_k, aldosterone, catecholamines, metanephrines, he4, roma_score, iga, igm, complement_c3, complement_c4, lymphocyte_subsets.

## Specialty coverage (number of biomarkers, many-to-many)
Endocrinology 36 · Hematology 20 · Immunology & Rheumatology 17 · Gastroenterology & Hepatology 16 · Nephrology 14 · Cardiology 14 · Oncology 10 · Clinical Nutrition & Toxicology 9 · Preventive & Longevity Medicine 9 · Clinical Nutrition 8.

## Unit inconsistencies across repositories
| Biomarker | llm_insight / UI | bioage_xgb | bioage_v2 |
|---|---|---|---|
| Albumin | g/dL | g/L (`albumin_gL`) | g/L (`Albumin_gL`) |
| Creatinine | mg/dL | µmol/L (`creat_umol`) | µmol/L (`Creatinine_umolL`) |
| Glucose | mg/dL (`fasting_blood_sugar`) | mmol/L | mmol/L |
| CRP | **hs-CRP mg/L** | **ln(CRP mg/dL)** (`lncrp`) | **mg/dL** (`CRP_mg_dL`) |
| WBC | 10^3/µL | not stated | 10^9/L (numerically equal) |
| Lymphocytes, MCV, RDW, ALP | %, fL, %, U/L | unit not stated in repo | %, fL, %, U/L |

Inconsistencies inside the same file: `anca` described as IU/mL but ref unit is "titer" (`<1:20`); `anti_ena` described as titer but ref unit is "index"; `ana` is a float but its range is a titer (`<1:80`).

## Notable findings and bugs
1. **Possible CRP unit error (high impact).** The bioage_v2 scaler mean for `CRP_mg_dL` is 4.52 (SD 4.33). A population mean of about 4.5 mg/dL (about 45 mg/L) is implausible, so the training data were probably in mg/L. The demo UI divides hs-CRP by 10 before sending it to both models (`combined/static/index.html:311-313`). If the training data really were mg/L, this shifts the CRP input by about 2.6 SD for v2 and by ln(10) for xgb. Needs validation against the training data.
2. **Lymphocyte % scaler SD = 30.7** (mean 38.4). This is unusually wide for a percentage and may mean mixed units in training. Glucose mean 7.09 mmol/L (about 128 mg/dL) and RDW mean 15.8% point to a sicker or older training cohort.
3. **Default values sent to the LLM as if they were patient data (high impact).** Every `BiomarkerRequest` field has a "normal" default. The UI sends only the fields the user fills in, so the other ~70 markers are filled with defaults and passed to the LLM as real values (`build_prompt_context`, app.py:615).
4. **Pediatric ranges are never used.** `get_reference` keeps only `gender in [gender, "all"]`, so the "children" entries (creatinine, uric_acid, phosphorus, insulin) never match. For creatinine there is no "all" fallback, so minors get an empty reference.
5. **Overlapping strata at the boundaries.** The age test is inclusive at both ends (e.g. creatinine 18-60 and 60-90), so at age 60 two ranges come back. The UI `refFor` silently takes the first one.
6. **Latent KeyError.** `parse_medical_report` appends to `data["biomarker_table"]`, but that key is commented out (app.py:699 vs 776). It crashes if the LLM ever outputs a "### Tabular Mapping" section.
7. **Dead branch.** `if display_name=="Mineral & Heavy Metal"` (app.py:725) never matches, because the display name is "Mineral and Heavy Metal".
8. **Values that need checking:** selenium range 460-1430 µg/L (default 500), which looks like a different unit; ApoA-1 in µmol/L; serum osmolality range 240-321 is very wide; HDL ">44"; fasting glucose "<92".
9. **Naming problems.** `hb1ac` should be HbA1c; `ld` is LDH; `estrogen` holds estradiol; the prompt misspells "Metonephrines"; amylase and lipase sit in the Kidney section; magnesium sits in the Liver schema section but is listed under Mineral and Bone Health in the prompt.
10. **Model input contracts:** bioage_xgb types `age` as int and uses a pandas DataFrame with named columns. bioage_v2 uses positional order, which matches the scaler order. Neither model service validates units or ranges. The xgb pickle and the sklearn pickles were saved with older library versions (InconsistentVersionWarning on load).
11. Bio-age models use no other biomarkers. 127 of 136 markers feed only the LLM, or nothing at all.

## Files
- `COMPLETE_BIOMARKER_INVENTORY.csv` (137 rows incl. chronological_age covariate)
- `BIOMARKER_REGISTRY.json`
- `BIOMARKER_MODEL_MAPPING.csv`
- `BIOMARKER_DEPARTMENT_MAPPING.csv`
- `BIOMARKER_DISEASE_MAPPING.csv`

Disease mappings are conservative general associations (basis `standard_clinical_knowledge`) unless marked `model feature`. Tumor markers are "descriptive only, not diagnostic". All ranges are verbatim from the repo and none have been medically validated.
