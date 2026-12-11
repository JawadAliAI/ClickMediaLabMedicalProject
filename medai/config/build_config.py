"""Generates classification.json and assessments.json. Only registry biomarkers are used
(the script asserts this). Re-run after editing:  python medai/config/build_config.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REG = json.load(open(HERE.parent / "registry" / "BIOMARKER_REGISTRY.json", encoding="utf-8"))
IDS = {b["id"] for b in REG["biomarkers"]}
GENERAL = {"age", "sex"}

COMMON_PANEL_LIMITS = [
    "Descriptive only: compares each value with the report's or the registry's reference range. It is not a diagnosis.",
    "Reference ranges in the registry come from repository sources, have not been clinically reviewed, and may differ from the reporting laboratory's ranges.",
    "A missing marker is reported as missing. It is never imputed.",
    "Results must be interpreted by a qualified clinician in clinical context.",
]

# Conservative physiological plausibility bounds in REGISTRY CANONICAL units. Values outside are
# rejected as 'invalid' (probable unit/entry error), not flagged as abnormal.
PLAUS = {
    "albumin": [1.0, 7.0], "total_protein": [2.0, 15.0], "globulin": [0.5, 10.0],
    "creatinine": [0.1, 25.0], "urea": [1.0, 400.0], "uric_acid": [0.5, 25.0],
    "fasting_blood_sugar": [20.0, 1000.0], "hb1ac": [3.0, 20.0], "insulin": [0.1, 1000.0],
    "hs_crp": [0.01, 500.0], "lymphocytes": [1.0, 99.0], "mcv": [50.0, 150.0], "rdw": [8.0, 35.0],
    "alp": [5.0, 3000.0], "wbc": [0.1, 500.0], "hemoglobin": [2.0, 25.0],
    "sodium": [100.0, 185.0], "potassium": [1.5, 10.0], "chloride": [60.0, 140.0], "bicarbonate": [3.0, 60.0],
    "calcium": [3.0, 20.0], "phosphorus": [0.5, 15.0], "magnesium": [0.3, 10.0], "egfr": [1.0, 200.0],
    "total_cholesterol": [30.0, 1500.0], "ldl": [5.0, 1000.0], "hdl": [3.0, 250.0], "triglycerides": [10.0, 10000.0],
    "alt": [1.0, 20000.0], "ast": [1.0, 20000.0], "ggt": [1.0, 5000.0], "total_bilirubin": [0.05, 60.0],
    "tsh": [0.001, 500.0], "chronological_age": [0, 130],
}

# Bio-age model input transforms (CONFIGURABLE; see medai/core/OPEN_QUESTIONS.md Q1).
MODEL_TRANSFORMS = {
    "bioage_xgb": {
        "endpoint": "http://127.0.0.1:8002/predict", "registry_model_id": "bioage_xgb_v1",
        "response_key": "Predicted Biological Age of Patient",
        "age_range": [21, 85],
        "features": [
            {"field": "age", "source": "age", "unit": "years", "cast": "int"},
            {"field": "albumin_gL", "source": "albumin", "unit": "g/L"},
            {"field": "creat_umol", "source": "creatinine", "unit": "umol/L"},
            {"field": "glucose_mmol", "source": "fasting_blood_sugar", "unit": "mmol/L"},
            {"field": "lncrp", "source": "hs_crp", "unit": "mg/L", "divide_by": 10.0, "log": True},
            {"field": "lymph", "source": "lymphocytes", "unit": "%"},
            {"field": "mcv", "source": "mcv", "unit": "fL"},
            {"field": "rdw", "source": "rdw", "unit": "%"},
            {"field": "alp", "source": "alp", "unit": "U/L"},
            {"field": "wbc", "source": "wbc", "unit": "10^9/L"},
        ],
        "crp_convention": {"current": "lncrp = ln(hs-CRP mg/L / 10) = ln(mg/dL), same as the shipping UI (index.html CRP_LN_DIVISOR=10)",
                           "status": "unverified",
                           "evidence": "All XGB lncrp split thresholds are in [0.01, 1.54] (MODEL_AUDIT.md section 4). Typical ln(mg/dL) values are below 0, so the model may effectively ignore CRP. To use ln(mg/L) instead, set divide_by to 1.0."},
    },
    "bioage_v2": {
        "endpoint": "http://127.0.0.1:8003/predict", "registry_model_id": "bioage_linear_v2",
        "response_key": "predicted_biological_age",
        "age_range": [21, 85],
        "features": [
            {"field": "albumin_gl", "source": "albumin", "unit": "g/L"},
            {"field": "creatinine_umoll", "source": "creatinine", "unit": "umol/L"},
            {"field": "glucose_mmoll", "source": "fasting_blood_sugar", "unit": "mmol/L"},
            {"field": "crp_mgdl", "source": "hs_crp", "unit": "mg/L", "divide_by": 10.0},
            {"field": "lymphocyte_percent", "source": "lymphocytes", "unit": "%"},
            {"field": "mcv_fl", "source": "mcv", "unit": "fL"},
            {"field": "rdw_percent", "source": "rdw", "unit": "%"},
            {"field": "alkp_ul", "source": "alp", "unit": "U/L"},
            {"field": "wbc_10_9l", "source": "wbc", "unit": "10^9/L"},
            {"field": "chronic_age", "source": "age", "unit": "years"},
        ],
        "crp_convention": {"current": "crp_mgdl = hs-CRP mg/L / 10, same as the shipping UI",
                           "status": "unverified",
                           "evidence": "Scaler CRP mean 4.52 / SD 4.33 looks more like mg/L or synthetic data (MODEL_AUDIT.md). To send mg/L instead, set divide_by to 1.0."},
    },
}

BIOAGE9 = ["albumin", "creatinine", "fasting_blood_sugar", "hs_crp", "lymphocytes", "mcv", "rdw", "alp", "wbc"]
BIOAGE_UNITS = {"albumin": "g/L", "creatinine": "umol/L", "fasting_blood_sugar": "mmol/L", "hs_crp": "mg/L",
                "lymphocytes": "%", "mcv": "fL", "rdw": "%", "alp": "U/L", "wbc": "10^9/L"}
ML_LIMITS = [
    "Research and wellness estimate only. Not a diagnosis, disease risk or mortality prediction.",
    "Unvalidated model: the repository has no training data, metrics or validation evidence (MODEL_AUDIT.md).",
    "Chronological age dominates the prediction.",
    "Only valid for adults aged 21 to 85 (training range). All 9 markers plus age are required, with no imputation and no subsets.",
    "CRP unit convention is unverified (see OPEN_QUESTIONS.md Q1).",
]

A = []


def lab_panel(id_, name, sp, sub, cond, core, optional=(), desc="", extra_limits=(), min_core=1):
    A.append(dict(id=id_, name=name, specialty=sp, subspecialty=sub, condition=cond, description=desc or name,
                  general_inputs=["age", "sex"], required=[], optional=list(optional), alternatives=[list(core)],
                  min_available=min_core, units={}, validation={},
                  engine={"type": "descriptive", "ref": None}, output_type="lab_panel",
                  eligibility=f"At least {min_core} of the core markers must be confirmed: {', '.join(core)}.",
                  limitations=COMMON_PANEL_LIMITS + list(extra_limits),
                  evidence=["medai/registry/BIOMARKER_DEPARTMENT_MAPPING.csv"], clinical_review_status="unreviewed",
                  version="1.0.0"))


def add(**kw):
    base = dict(general_inputs=[], optional=[], alternatives=[], units={}, validation={},
                clinical_review_status="unreviewed", version="1.0.0", evidence=[])
    base.update(kw)
    A.append(base)


# ---------------- Endocrinology ----------------
lab_panel("endo.diabetes.glycemic_panel", "Glycemic panel", "endocrinology", "diabetes_metabolism", "diabetes",
          ["fasting_blood_sugar", "hb1ac"], ["insulin", "c_peptide", "homa_ir"],
          "Fasting glucose, HbA1c and related markers compared with their reference ranges.",
          ["Diabetes is diagnosed by a clinician using repeat or confirmatory testing. A single panel does not establish it."])
add(id="endo.diabetes.homa_ir", name="HOMA-IR (insulin resistance index)", specialty="endocrinology",
    subspecialty="diabetes_metabolism", condition="insulin_resistance",
    description="HOMA1-IR from fasting glucose and fasting insulin (Matthews 1985).",
    required=["fasting_blood_sugar", "insulin"], units={"fasting_blood_sugar": "mg/dL", "insulin": "uIU/mL"},
    engine={"type": "formula", "ref": "homa_ir_matthews_1985"}, output_type="clinical_score",
    eligibility="Needs confirmed fasting glucose and fasting insulin, ideally from the same draw.",
    limitations=["Both samples must be fasting and from the same draw. The system cannot verify this.",
                 "There is no universal HOMA-IR cut-off. Thresholds vary by population and assay, so none is applied.",
                 "Not valid on insulin therapy or in type 1 diabetes."],
    evidence=["Matthews DR et al. Diabetologia 1985;28:412-419"])
lab_panel("endo.thyroid.thyroid_panel", "Thyroid panel", "endocrinology", "thyroid", "thyroid_function",
          ["tsh", "free_t4", "free_t3", "total_t4", "total_t3"], ["reverse_t3", "tpo_ab", "tg_ab"],
          extra_limits=["Thyroid hormone ranges change in pregnancy and with illness and some medications."])
lab_panel("endo.adrenal.adrenal_panel", "Adrenal and neuroendocrine panel", "endocrinology", "adrenal_neuroendocrine",
          "adrenal_function", ["cortisol", "acth", "dhea_s", "aldosterone", "catecholamines", "metanephrines"], [],
          extra_limits=["Cortisol depends on the time of day and the collection protocol, which the system cannot verify."])
lab_panel("endo.metabolic.adipokines_growth", "Growth factor and adipokine panel", "endocrinology", "metabolic_hormones",
          "metabolic_hormones", ["igf1", "leptin", "adiponectin"], [],
          extra_limits=["IGF-1 ranges depend strongly on age, and adipokine ranges depend on the assay."])
lab_panel("endo.bone.bone_mineral_panel", "Bone and mineral panel", "endocrinology", "bone_mineral", "bone_mineral_metabolism",
          ["calcium", "phosphorus", "vitamin_d", "pth"], ["alp", "magnesium", "ionized_calcium"],
          extra_limits=["Does not assess bone density or fracture risk. A DXA scan or FRAX is needed for that, and neither is available here."])
lab_panel("endo.reproductive.male_hormones", "Male sex-hormone panel", "endocrinology", "reproductive", "male_hypogonadism_screen",
          ["total_testosterone", "free_testosterone", "shbg", "lh", "fsh"], ["estrogen", "prolactin", "dhea_s"],
          extra_limits=["Testosterone should be measured in a morning sample and confirmed with a repeat test. Ranges are sex-specific, so set sex in the profile."])
lab_panel("endo.reproductive.female_hormones", "Female sex-hormone panel", "endocrinology", "reproductive", "female_reproductive_hormones",
          ["estrogen", "progesterone", "lh", "fsh"], ["prolactin", "shbg", "dhea_s", "total_testosterone"],
          extra_limits=["Ranges depend on the menstrual cycle phase and menopausal status, which are not captured. Registry phase-specific ranges are not selected automatically."])

# ---------------- Hepatology / GI ----------------
lab_panel("hep.liver.liver_function_panel", "Liver function panel", "hepatology_gi", "hepatology", "liver_function",
          ["alt", "ast", "alp", "ggt", "total_bilirubin", "albumin"],
          ["direct_bilirubin", "indirect_bilirubin", "total_protein", "globulin", "albumin_globulin_ratio", "ld", "ammonia"],
          extra_limits=["Does not stage fibrosis. FIB-4 needs a platelet count with a unit, which the registry does not define, so FIB-4 is not offered."])
lab_panel("gi.pancreas.pancreatic_enzymes", "Pancreatic enzymes", "hepatology_gi", "pancreas", "pancreatic_enzymes",
          ["amylase", "lipase"], [], extra_limits=["Acute pancreatitis is a clinical and imaging diagnosis. Seek urgent care for severe abdominal pain."])

# ---------------- Nephrology ----------------
lab_panel("neph.kidney.kidney_function_panel", "Kidney function panel", "nephrology", "renal_function", "kidney_function",
          ["creatinine", "urea", "egfr"], ["uric_acid", "bicarbonate"],
          extra_limits=["CKD needs abnormal results for 3 months or longer and urine albumin testing, which is not in the registry."])
add(id="neph.ckd.egfr_ckdepi_2021", name="eGFR (CKD-EPI 2021, race-free)", specialty="nephrology", subspecialty="renal_function",
    condition="chronic_kidney_disease", description="Estimated GFR from serum creatinine, age and sex (CKD-EPI 2021 creatinine equation).",
    general_inputs=["age", "sex"], required=["creatinine"], units={"creatinine": "mg/dL"},
    validation={"age": [18, 120]}, engine={"type": "formula", "ref": "egfr_ckdepi_2021"}, output_type="clinical_score",
    eligibility="Adults aged 18 or older with a confirmed serum creatinine, age and sex.",
    limitations=["Only valid at steady-state creatinine. Not valid in acute kidney injury, pregnancy, extremes of muscle mass, or amputees.",
                 "The KDIGO G category is a GFR category only. CKD staging also needs albuminuria and chronicity.",
                 "Assumes an IDMS-traceable creatinine assay."],
    evidence=["Inker LA et al. N Engl J Med 2021;385:1737-1749", "KDIGO 2024 CKD guideline GFR categories"])
lab_panel("neph.electrolytes.electrolyte_panel", "Electrolytes and minerals", "nephrology", "electrolytes", "electrolyte_balance",
          ["sodium", "potassium", "chloride", "bicarbonate"], ["calcium", "ionized_calcium", "phosphorus", "magnesium", "serum_osmolality"],
          extra_limits=["A severely abnormal potassium or sodium may need urgent care. Contact a clinician."])
lab_panel("neph.gout.uric_acid", "Uric acid", "nephrology", "renal_function", "hyperuricemia", ["uric_acid"], [],
          extra_limits=["Hyperuricemia alone does not establish gout."])

# ---------------- Cardiology ----------------
lab_panel("cardio.lipids.lipid_panel", "Lipid panel", "cardiology", "lipidology", "dyslipidemia",
          ["total_cholesterol", "ldl", "hdl", "triglycerides"],
          ["non_hdl_cholesterol", "cholesterol_hdl_ratio", "apo_a1", "apo_b", "apo_ratio"],
          extra_limits=["This is not a cardiovascular risk score. See cardio.risk.ascvd_10y, which is unsupported."])
lab_panel("cardio.inflammation.cv_inflammation", "Cardiovascular inflammation markers", "cardiology", "preventive_cardiology",
          "vascular_inflammation", ["hs_crp", "homocysteine"], [],
          extra_limits=["hs-CRP is affected by acute infection or inflammation. Repeat it when well."])
lab_panel("cardio.injury.cardiac_markers", "Cardiac enzymes and natriuretic peptide", "cardiology", "cardiac_injury",
          "cardiac_injury_markers", ["ck", "ck_mb", "nt_probnp"], [],
          extra_limits=["NOT for ruling acute myocardial infarction in or out (troponin is not in the registry). Chest pain needs emergency care."])
add(id="cardio.risk.ascvd_10y", name="10-year ASCVD risk (PCE / PREVENT)", specialty="cardiology", subspecialty="preventive_cardiology",
    condition="atherosclerotic_cvd_risk", description="Not supported: needs blood pressure, smoking status, diabetes status and treatment, none of which are in the registry.",
    required=[], engine={"type": "unsupported", "ref": None}, output_type="unsupported",
    eligibility="Unsupported.", limitations=["Inputs (systolic BP, BP treatment, smoking, diabetes) are not captured. No score is produced."],
    evidence=["registry lacks non-lab risk inputs"])

# ---------------- Hematology ----------------
lab_panel("heme.cbc.complete_blood_count", "Complete blood count", "hematology", "cbc", "blood_count",
          ["hemoglobin", "wbc", "mcv", "rdw", "platelet_count", "hematocrit", "rbc_count"],
          ["mch", "mchc", "lymphocytes", "neutrophils", "monocytes", "eosinophils", "basophils"],
          extra_limits=["Some CBC indices (platelets, RBC, MCH, MCHC, differentials) have no unit or range in the registry. They are shown but cannot be flagged."])
lab_panel("heme.iron.iron_studies", "Iron studies", "hematology", "iron_studies", "iron_status",
          ["iron", "ferritin", "tibc", "transferrin_saturation"], ["transferrin", "soluble_transferrin_receptor", "hemoglobin"],
          extra_limits=["Ferritin rises with inflammation. The ferritin range is not in the registry."])

# ---------------- Immunology / Rheumatology ----------------
lab_panel("immuno.autoimmune.autoantibody_panel", "Autoantibody panel", "immunology_rheumatology", "autoantibodies",
          "autoimmune_screen", ["ana", "anti_ccp", "dsdna", "ssa_ssb", "rnp", "sm_antibodies", "anca", "anti_ena"], [],
          extra_limits=["Positive autoantibodies occur in healthy people. Autoimmune disease is a clinical diagnosis made by a rheumatologist."])
lab_panel("immuno.immunoglobulins.immunoglobulin_complement", "Immunoglobulins and complement", "immunology_rheumatology",
          "immunoglobulins", "immune_status", ["igg", "iga", "igm", "complement_c3", "complement_c4"], ["lymphocyte_subsets"])
lab_panel("immuno.allergy.allergy_markers", "Allergy markers", "immunology_rheumatology", "allergy", "atopy",
          ["ige", "allergy_panel"], [], extra_limits=["Total IgE does not identify the specific allergen."])
lab_panel("immuno.inflammation.cytokines", "Inflammatory cytokines", "immunology_rheumatology", "cytokines", "systemic_inflammation",
          ["il6", "tnf", "hs_crp"], [], extra_limits=["Cytokine assays are research-grade and assay-specific."])

# ---------------- Oncology (descriptive only) ----------------
lab_panel("onco.tumor_markers.tumor_marker_panel", "Tumor markers (descriptive only)", "oncology", "tumor_markers",
          "tumor_marker_monitoring", ["psa", "cea", "ca125", "ca19_9", "ca15_3", "afp", "calcitonin", "he4"], ["roma_score"],
          extra_limits=["TUMOR MARKERS CANNOT DETECT OR EXCLUDE CANCER. They are not screening tests, apart from PSA in shared decision-making with a doctor.",
                        "Raised values occur in benign conditions, and normal values occur in cancer.",
                        "Used only for monitoring known disease under an oncologist. Discuss any result with your doctor."])
add(id="onco.screening.cancer_detection", name="Cancer detection / risk prediction", specialty="oncology", subspecialty="tumor_markers",
    condition="cancer", description="Not supported. No validated cancer detection model exists in this platform.",
    required=[], engine={"type": "unsupported", "ref": None}, output_type="unsupported", eligibility="Unsupported.",
    limitations=["No validated model exists. Tumor markers must not be used to detect or exclude cancer."], evidence=[])

# ---------------- Nutrition / vitamins / minerals / toxicology ----------------
lab_panel("nutr.vitamins.vitamin_panel", "Vitamin panel", "nutrition", "vitamins", "vitamin_status",
          ["vitamin_d", "vitamin_b12", "folate", "vitamin_b6", "vitamin_c", "vitamin_a", "vitamin_e", "vitamin_k"], [])
lab_panel("nutr.minerals.trace_elements", "Trace elements and minerals", "nutrition", "minerals", "mineral_status",
          ["zinc", "copper", "selenium", "magnesium", "manganese"], [])
lab_panel("nutr.toxicology.heavy_metals", "Heavy metals", "nutrition", "toxicology", "heavy_metal_exposure",
          ["lead", "mercury", "cadmium", "arsenic"], [],
          extra_limits=["The registry has no units or ranges for heavy metals, so values are shown unflagged. Suspected poisoning needs urgent care."])

# ---------------- Geroscience ----------------
for mid, nm in (("bioage_xgb", "Biological age (XGBoost model, unvalidated)"), ("bioage_v2", "Biological age (linear model v2, unvalidated)")):
    add(id=f"gero.bioage.{mid}", name=nm, specialty="geroscience", subspecialty="biological_age", condition="biological_aging",
        description="ML estimate of biological age from the 9 PhenoAge biomarkers plus chronological age.",
        general_inputs=["age"], required=list(BIOAGE9), units=dict(BIOAGE_UNITS), validation={"age": [21, 85]},
        engine={"type": "model", "ref": mid}, output_type="biological_age",
        eligibility="Adults aged 21 to 85. All 9 biomarkers must be confirmed, plus age. Subsets are never sent.",
        limitations=list(ML_LIMITS), evidence=["medai/models/MODEL_REGISTRY.json", "medai/models/MODEL_AUDIT.md"])
add(id="gero.bioage.phenoage_levine_2018", name="Phenotypic Age (Levine 2018 formula)", specialty="geroscience",
    subspecialty="biological_age", condition="biological_aging",
    description="Published closed-form PhenoAge (Levine et al. 2018), computed deterministically.",
    general_inputs=["age"], required=list(BIOAGE9), units=dict(BIOAGE_UNITS), validation={"age": [20, 85]},
    engine={"type": "formula", "ref": "phenoage_levine_2018"}, output_type="biological_age",
    eligibility="Adults (the NHANES III derivation cohort was aged 20 and over). All 9 biomarkers plus age are required.",
    limitations=["Research and wellness measure. It was derived to predict mortality in NHANES III and is not a diagnosis.",
                 "Uses ln(CRP in mg/dL), as published. hs-CRP in mg/L is divided by 10.",
                 "Acute illness (infection raises CRP and WBC) distorts the result. Use labs taken when well.",
                 "Population calibration outside US NHANES is uncertain."],
    evidence=["Levine ME et al. Aging 2018;10(4):573-591. doi:10.18632/aging.101414"])

# ---------------- checks + classification ----------------
for a in A:
    for g in [a["required"], a["optional"], *a["alternatives"]]:
        for b in g:
            assert b in IDS, (a["id"], b)
    for b in a["units"]:
        assert b in IDS, b

SPECIALTY_NAMES = {"endocrinology": "Endocrinology", "hepatology_gi": "Hepatology & Gastroenterology",
                   "nephrology": "Nephrology", "cardiology": "Cardiology", "hematology": "Hematology",
                   "immunology_rheumatology": "Immunology & Rheumatology", "oncology": "Oncology (descriptive only)",
                   "nutrition": "Nutrition, Vitamins, Minerals & Toxicology", "geroscience": "Geroscience / Longevity"}
tree = {}
for a in A:
    sp = tree.setdefault(a["specialty"], {"id": a["specialty"], "name": SPECIALTY_NAMES[a["specialty"]], "subspecialties": {}})
    sub = sp["subspecialties"].setdefault(a["subspecialty"], {"id": a["subspecialty"],
                                                              "name": a["subspecialty"].replace("_", " ").title(), "conditions": {}})
    c = sub["conditions"].setdefault(a["condition"], {"id": a["condition"], "name": a["condition"].replace("_", " ").title(),
                                                      "assessments": []})
    c["assessments"].append(a["id"])
classification = {"version": "1.0.0", "clinical_review_status": "unreviewed", "specialties": [
    {**sp, "subspecialties": [{**s, "conditions": list(s["conditions"].values())} for s in sp["subspecialties"].values()]}
    for sp in tree.values()]}

assessments = {"version": "1.0.0", "registry_version": REG.get("version"), "clinical_review_status": "unreviewed",
               "plausibility_bounds_canonical": PLAUS, "model_transforms": MODEL_TRANSFORMS, "assessments": A}
json.dump(classification, open(HERE / "classification.json", "w", encoding="utf-8"), indent=1)
json.dump(assessments, open(HERE / "assessments.json", "w", encoding="utf-8"), indent=1)
print(len(A), "assessments")
