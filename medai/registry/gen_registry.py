import ast, csv, json, re, sys, datetime
from pathlib import Path
ROOT = Path(sys.argv[1]); OUT = ROOT / "medai" / "registry"
INS = "LLMSMedicalnsightAPIWithJSONRefRanges/app.py"
UI = "combined/static/index.html"
XGBF = "Biological_Age_Prediction/main.py"; V2F = "Biological_age/Modelapi.py"
src = (ROOT / INS).read_text(encoding="utf-8"); lines = src.splitlines()
tree = ast.parse(src)

# ---- schema fields (with section comments) ----
schema = {}
cls = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "BiomarkerRequest"][0]
section_at = {}
cur = None
for i, l in enumerate(lines, 1):
    m = re.match(r"\s*# -+ (.+?) -+", l)
    if m: cur = m.group(1).strip()
    section_at[i] = cur
for st in cls.body:
    if isinstance(st, ast.AnnAssign):
        name = st.target.id
        call = st.value
        kw = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
        schema[name] = dict(line=st.lineno, desc=kw.get("description", ""), default=kw.get("default"), section=section_at[st.lineno])
# ---- ref dict ----
ref_node = [n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ref"][0]
d = ref_node.value.args[0]
ref = {}
for k, v in zip(d.keys, d.values):
    ref[ast.literal_eval(k)] = dict(line=k.lineno, entries=ast.literal_eval(v))

def desc_unit(desc):
    m = re.search(r"\(([^()]*)\)\s*$", desc) or re.search(r" in (.+)$", desc)
    if not m: return ""
    u = m.group(1).replace("×", "x")
    if u.lower() in ("s", "titer", "index") or "IgE" in u: return u if u.lower() in ("titer", "index") else ""
    return u

DEMOGRAPHIC = {"id", "age", "gender", "height", "weight"}
SECTION_KEY = {"Kidney Function": "kidney_function_test", "Basic Check-up": "basic_checkup_cbc_hematology",
    "Diabetic Profile": "diabetic_profile", "Lipid Profile": "lipid_profile", "Liver Function": "liver_function_test",
    "Cardiac Profile": "cardiac_profile", "Mineral & Heavy Metal": "mineral_heavy_metal", "Iron Profile": "iron_profile",
    "Vitamins": "vitamins", "Hormone Profile": "hormone_profile_comprehensive", "Thyroid Profile": "thyroid_profile",
    "Adrenal / Stress / Other Hormones": "adrenal_stress_hormones", "Blood Marker Cancer Profile": "blood_marker_cancer_profile",
    "Immune Profile": "immune_profile"}
SPEC = {  # system_analysis key -> (specialty, subspecialty)
    "kidney_function_test": ("Nephrology", "Renal function / electrolytes"),
    "liver_function_test": ("Gastroenterology & Hepatology", "Hepatology"),
    "diabetic_profile": ("Endocrinology", "Diabetes & metabolism"),
    "lipid_profile": ("Cardiology", "Preventive cardiology / lipidology"),
    "thyroid_profile": ("Endocrinology", "Thyroid"),
    "adrenal_stress_hormones": ("Endocrinology", "Adrenal / neuroendocrine / metabolic hormones"),
    "mineral_heavy_metal": ("Clinical Nutrition & Toxicology", "Trace elements / heavy metals"),
    "blood_marker_cancer_profile": ("Oncology", "Tumor markers (descriptive only, not diagnostic)"),
    "basic_checkup_cbc_hematology": ("Hematology", "Complete blood count"),
    "hormone_profile_comprehensive": ("Endocrinology", "Reproductive / sex hormones"),
    "cardiac_profile": ("Cardiology", "Cardiac injury / inflammation markers"),
    "iron_profile": ("Hematology", "Iron studies"),
    "bone_health": ("Endocrinology", "Bone & mineral metabolism"),
    "vitamins": ("Clinical Nutrition", "Vitamins"),
    "immune_profile": ("Immunology & Rheumatology", "Autoantibodies / immunoglobulins / cytokines"),
}
DISPLAY = {"kidney_function_test": "Kidney Function Test", "basic_checkup_cbc_hematology": "Basic Check-up",
    "hormone_profile_comprehensive": "Hormone Profile (Comprehensive)", "liver_function_test": "Liver Function Test",
    "diabetic_profile": "Diabetic Profile", "lipid_profile": "Lipid Profile", "cardiac_profile": "Cardiac Profile",
    "mineral_heavy_metal": "Mineral and Heavy Metal", "iron_profile": "Iron Profile", "bone_health": "Bone Health",
    "vitamins": "Vitamins", "thyroid_profile": "Thyroid Profile", "adrenal_stress_hormones": "Adrenal Function",
    "blood_marker_cancer_profile": "Blood Marker Cancer Profile", "immune_profile": "Immune Profile"}
PROMPT_LINE = {k: next(i for i, l in enumerate(lines, 1) if l.strip() == f"**{v}**") for k, v in DISPLAY.items()}
# biomarkers named in each prompt section (verbatim names mapped to canonical ids) -- from prompt text lines 815-857
PROMPT_MEMBERS = {
 "kidney_function_test": "urea creatinine egfr uric_acid sodium potassium chloride phosphorus calcium ionized_calcium bicarbonate serum_osmolality amylase lipase",
 "basic_checkup_cbc_hematology": "hemoglobin hematocrit rbc_count mcv mch mchc rdw platelet_count wbc neutrophils lymphocytes monocytes eosinophils basophils",
 "hormone_profile_comprehensive": "total_testosterone free_testosterone shbg estrogen progesterone lh fsh prolactin dhea_s",
 "liver_function_test": "alt ast alp ggt ld total_bilirubin direct_bilirubin indirect_bilirubin albumin globulin total_protein albumin_globulin_ratio ammonia",
 "diabetic_profile": "fasting_blood_sugar hb1ac insulin c_peptide homa_ir",
 "lipid_profile": "total_cholesterol ldl hdl triglycerides non_hdl_cholesterol apo_a1 apo_b apo_ratio cholesterol_hdl_ratio",
 "cardiac_profile": "hs_crp ck ck_mb homocysteine nt_probnp",
 "mineral_heavy_metal": "zinc copper selenium magnesium manganese lead mercury cadmium arsenic",
 "iron_profile": "iron tibc transferrin_saturation ferritin soluble_transferrin_receptor",
 "bone_health": "vitamin_d calcium phosphorus magnesium alp pth",
 "vitamins": "vitamin_d vitamin_b12 folate vitamin_b6 vitamin_c vitamin_a vitamin_e vitamin_k",
 "thyroid_profile": "tsh free_t4 free_t3 total_t3 total_t4 reverse_t3 tpo_ab tg_ab",
 "adrenal_stress_hormones": "cortisol acth dhea_s igf1 leptin adiponectin aldosterone catecholamines metanephrines",
 "blood_marker_cancer_profile": "cea ca19_9 ca125 ca15_3 afp psa he4 roma_score calcitonin",
 "immune_profile": "igg iga igm ige ana anti_ena dsdna anti_ccp anca complement_c3 complement_c4 il6 lymphocyte_subsets",
}
PROMPT_MEMBERS = {k: v.split() for k, v in PROMPT_MEMBERS.items()}

# canonical names / aliases
NAMES = {
 "urea": ("Urea (serum)", "", "BUN (related, not identical)"), "creatinine": ("Creatinine (serum)", "Cr", "creat"),
 "uric_acid": ("Uric acid", "UA", "urate"), "calcium": ("Calcium (total, serum)", "Ca", ""), "phosphorus": ("Phosphorus (serum)", "P|PO4", "phosphate"),
 "sodium": ("Sodium", "Na", ""), "potassium": ("Potassium", "K", ""), "chloride": ("Chloride", "Cl", ""), "amylase": ("Amylase", "", ""),
 "lipase": ("Lipase", "", ""), "bicarbonate": ("Bicarbonate", "HCO3", "total CO2"), "egfr": ("Estimated glomerular filtration rate", "eGFR", ""),
 "serum_osmolality": ("Serum osmolality", "", ""), "ionized_calcium": ("Ionized calcium", "iCa", ""),
 "wbc": ("White blood cell count", "WBC", "leukocyte count"), "hemoglobin": ("Hemoglobin", "Hb|Hgb", ""),
 "mcv": ("Mean corpuscular volume", "MCV", ""), "rdw": ("Red cell distribution width", "RDW", ""), "lymphocytes": ("Lymphocytes (%)", "LYM%", "lymphocyte percentage"),
 "fasting_blood_sugar": ("Fasting plasma glucose", "FBS|FPG", "fasting glucose|glucose"), "hb1ac": ("Hemoglobin A1c", "HbA1c", "glycated hemoglobin"),
 "insulin": ("Insulin (fasting)", "", ""), "c_peptide": ("C-peptide", "", ""), "homa_ir": ("HOMA-IR", "HOMA-IR", "homeostatic model assessment of insulin resistance"),
 "total_cholesterol": ("Total cholesterol", "TC", ""), "ldl": ("LDL cholesterol", "LDL-C", ""), "hdl": ("HDL cholesterol", "HDL-C", "HDL direct"),
 "cholesterol_hdl_ratio": ("Total cholesterol/HDL ratio", "TC/HDL", ""), "triglycerides": ("Triglycerides", "TG", ""),
 "apo_a1": ("Apolipoprotein A-1", "ApoA1", ""), "apo_b": ("Apolipoprotein B", "ApoB", ""), "apo_ratio": ("ApoB/ApoA-1 ratio", "", ""),
 "albumin": ("Albumin (serum)", "ALB", ""), "total_protein": ("Total protein", "TP", ""), "alt": ("Alanine aminotransferase", "ALT|SGPT", ""),
 "ast": ("Aspartate aminotransferase", "AST|SGOT", ""), "alp": ("Alkaline phosphatase", "ALP|ALKP", ""), "ggt": ("Gamma-glutamyl transferase", "GGT", ""),
 "ld": ("Lactate dehydrogenase", "LDH|LD", ""), "globulin": ("Globulin", "", ""), "albumin_globulin_ratio": ("Albumin/globulin ratio", "A/G", ""),
 "magnesium": ("Magnesium", "Mg", ""), "total_bilirubin": ("Total bilirubin", "TBIL", ""), "direct_bilirubin": ("Direct bilirubin", "DBIL", "conjugated bilirubin"),
 "indirect_bilirubin": ("Indirect bilirubin", "", "unconjugated bilirubin"), "ammonia": ("Ammonia", "NH3", ""),
 "hs_crp": ("C-reactive protein (high-sensitivity)", "hs-CRP|CRP", "C-reactive protein"), "ck": ("Creatine kinase", "CK|CPK", ""), "ck_mb": ("Creatine kinase-MB", "CK-MB", ""),
 "homocysteine": ("Homocysteine", "Hcy", ""), "zinc": ("Zinc", "Zn", ""), "copper": ("Copper", "Cu", ""), "selenium": ("Selenium", "Se", ""),
 "iron": ("Serum iron", "Fe", ""), "tibc": ("Total iron-binding capacity", "TIBC", ""), "transferrin": ("Transferrin", "", ""),
 "vitamin_d": ("Vitamin D (25-OH)", "25(OH)D", ""), "vitamin_b12": ("Vitamin B12", "B12", "cobalamin"),
 "total_testosterone": ("Total testosterone", "TT", ""), "free_testosterone": ("Free testosterone", "FT", ""), "estrogen": ("Estradiol", "E2", "estrogen"),
 "progesterone": ("Progesterone", "", ""), "dhea_s": ("DHEA-sulfate", "DHEA-S", ""), "shbg": ("Sex hormone-binding globulin", "SHBG", ""),
 "lh": ("Luteinizing hormone", "LH", ""), "fsh": ("Follicle-stimulating hormone", "FSH", ""), "tsh": ("Thyroid-stimulating hormone", "TSH", ""),
 "free_t3": ("Free T3", "FT3", ""), "free_t4": ("Free T4", "FT4", ""), "total_t3": ("Total T3", "TT3", ""), "total_t4": ("Total T4", "TT4", ""),
 "reverse_t3": ("Reverse T3", "rT3", ""), "tpo_ab": ("Thyroid peroxidase antibodies", "TPO Ab|anti-TPO", ""), "tg_ab": ("Thyroglobulin antibodies", "TG Ab|anti-Tg", ""),
 "cortisol": ("Cortisol", "", "morning cortisol"), "acth": ("Adrenocorticotropic hormone", "ACTH", ""), "igf1": ("Insulin-like growth factor 1", "IGF-1", ""),
 "leptin": ("Leptin", "", ""), "adiponectin": ("Adiponectin", "", ""), "ca125": ("Cancer antigen 125", "CA125", ""), "ca15_3": ("Cancer antigen 15-3", "CA15-3", ""),
 "ca19_9": ("Carbohydrate antigen 19-9", "CA19-9", ""), "psa": ("Prostate-specific antigen", "PSA", ""), "cea": ("Carcinoembryonic antigen", "CEA", ""),
 "calcitonin": ("Calcitonin", "", ""), "afp": ("Alpha-fetoprotein", "AFP", ""), "tnf": ("Tumor necrosis factor", "TNF", "TNF-alpha"),
 "ana": ("Antinuclear antibodies", "ANA", ""), "ige": ("Immunoglobulin E (total)", "IgE", ""), "igg": ("Immunoglobulin G", "IgG", ""),
 "anti_ccp": ("Anti-cyclic citrullinated peptide antibodies", "anti-CCP", ""), "dsdna": ("Anti-double-stranded DNA antibodies", "anti-dsDNA", ""),
 "ssa_ssb": ("Anti-SSA/SSB antibodies", "SSA/SSB|Ro/La", ""), "rnp": ("Anti-RNP antibodies", "RNP", ""), "sm_antibodies": ("Anti-Smith antibodies", "anti-Sm", ""),
 "anca": ("Anti-neutrophil cytoplasmic antibodies", "ANCA", ""), "anti_ena": ("Anti-extractable nuclear antigen antibodies", "ENA", ""),
 "il6": ("Interleukin-6", "IL-6", ""), "allergy_panel": ("Comprehensive allergy profile", "", "specific IgE / food IgG panel"),
 # prompt-only
 "hematocrit": ("Hematocrit", "Hct", ""), "rbc_count": ("Red blood cell count", "RBC", ""), "mch": ("Mean corpuscular hemoglobin", "MCH", ""),
 "mchc": ("Mean corpuscular hemoglobin concentration", "MCHC", ""), "platelet_count": ("Platelet count", "PLT", ""), "neutrophils": ("Neutrophils", "", ""),
 "monocytes": ("Monocytes", "", ""), "eosinophils": ("Eosinophils", "", ""), "basophils": ("Basophils", "", ""), "prolactin": ("Prolactin", "PRL", ""),
 "non_hdl_cholesterol": ("Non-HDL cholesterol", "non-HDL-C", ""), "nt_probnp": ("NT-proBNP", "NT-proBNP", ""), "manganese": ("Manganese", "Mn", ""),
 "lead": ("Lead", "Pb", ""), "mercury": ("Mercury", "Hg", ""), "cadmium": ("Cadmium", "Cd", ""), "arsenic": ("Arsenic", "As", ""),
 "transferrin_saturation": ("Transferrin saturation", "TSAT", ""), "ferritin": ("Ferritin", "", ""), "soluble_transferrin_receptor": ("Soluble transferrin receptor", "sTfR", ""),
 "pth": ("Parathyroid hormone", "PTH", ""), "folate": ("Folate", "", "folic acid"), "vitamin_b6": ("Vitamin B6", "", "pyridoxine"), "vitamin_c": ("Vitamin C", "", "ascorbic acid"),
 "vitamin_a": ("Vitamin A", "", "retinol"), "vitamin_e": ("Vitamin E", "", "tocopherol"), "vitamin_k": ("Vitamin K", "", ""), "aldosterone": ("Aldosterone", "", ""),
 "catecholamines": ("Catecholamines", "", ""), "metanephrines": ("Metanephrines", "", "written 'Metonephrines' in prompt (typo)"), "he4": ("Human epididymis protein 4", "HE4", ""),
 "roma_score": ("ROMA score", "ROMA", "Risk of Ovarian Malignancy Algorithm"), "iga": ("Immunoglobulin A", "IgA", ""), "igm": ("Immunoglobulin M", "IgM", ""),
 "complement_c3": ("Complement C3", "C3", ""), "complement_c4": ("Complement C4", "C4", ""), "lymphocyte_subsets": ("Lymphocyte subsets", "", "lymphocyte subsets (if tested)"),
 "chronological_age": ("Chronological age (covariate)", "", "age|chronic_age|ChronicAge"),
}
# verbatim prompt spellings for existing_names
PROMPT_SPELL = {"hematocrit": "Hematocrit", "rbc_count": "RBC count", "mch": "MCH", "mchc": "MCHC", "platelet_count": "Platelet count", "neutrophils": "Neutrophils",
 "monocytes": "Monocytes", "eosinophils": "Eosinophils", "basophils": "Basophils", "prolactin": "Prolactin", "non_hdl_cholesterol": "Non-HDL Cholesterol",
 "nt_probnp": "NT-proBNP", "manganese": "Manganese", "lead": "Lead", "mercury": "Mercury", "cadmium": "Cadmium", "arsenic": "Arsenic",
 "transferrin_saturation": "Transferrin Saturation", "ferritin": "Ferritin", "soluble_transferrin_receptor": "Soluble Transferrin Receptor", "pth": "PTH",
 "folate": "Folate", "vitamin_b6": "Vitamin B6", "vitamin_c": "Vitamin C", "vitamin_a": "Vitamin A", "vitamin_e": "Vitamin E", "vitamin_k": "Vitamin K",
 "aldosterone": "Aldosterone", "catecholamines": "Catecholamines", "metanephrines": "Metonephrines", "he4": "HE4", "roma_score": "ROMA score",
 "iga": "IgA", "igm": "IgM", "complement_c3": "Complement C3", "complement_c4": "C4", "lymphocyte_subsets": "lymphocyte subsets"}

# ---- models ----
MODELS = {
 "bioage_xgb": dict(file=XGBF, line0=29, features=[("chronological_age", "age", "years (int)", "", 29), ("albumin", "albumin_gL", "g/L", "", 30),
    ("creatinine", "creat_umol", "umol/L", "", 31), ("fasting_blood_sugar", "glucose_mmol", "mmol/L", "", 32),
    ("hs_crp", "lncrp", "ln(mg/dL) per field description", "ln", 33), ("lymphocytes", "lymph", "% (not stated in repo)", "", 34),
    ("mcv", "mcv", "fL (not stated in repo)", "", 35), ("rdw", "rdw", "% (not stated in repo)", "", 36), ("alp", "alp", "U/L (not stated in repo)", "", 37),
    ("wbc", "wbc", "10^9/L (not stated in repo; UI sends 10^3/uL value unchanged)", "", 38)]),
 "bioage_v2": dict(file=V2F, features=[("albumin", "Albumin_gL", "g/L", "StandardScaler", 36), ("creatinine", "Creatinine_umolL", "umol/L", "StandardScaler", 37),
    ("fasting_blood_sugar", "Glucose_mmolL", "mmol/L", "StandardScaler", 38), ("hs_crp", "CRP_mg_dL", "mg/dL", "StandardScaler", 39),
    ("lymphocytes", "Lymphocyte_percent", "%", "StandardScaler", 40), ("mcv", "MCV_fL", "fL", "StandardScaler", 41), ("rdw", "RDW_percent", "%", "StandardScaler", 42),
    ("alp", "ALKP_U_L", "U/L", "StandardScaler", 43), ("wbc", "WBC_10_9_L", "10^9/L", "StandardScaler", 44), ("chronological_age", "ChronicAge", "years", "StandardScaler", 45)]),
}
V2_API = {"albumin": "albumin_gl", "creatinine": "creatinine_umoll", "fasting_blood_sugar": "glucose_mmoll", "hs_crp": "crp_mgdl", "lymphocytes": "lymphocyte_percent",
          "mcv": "mcv_fl", "rdw": "rdw_percent", "alp": "alkp_ul", "wbc": "wbc_10_9l", "chronological_age": "chronic_age"}
SCALER = {"Albumin_gL": (40.29166188, 5.20975933), "Creatinine_umolL": (95.10147919, 33.48120817), "Glucose_mmolL": (7.09348639, 2.80377769),
 "CRP_mg_dL": (4.52306585, 4.32576906), "Lymphocyte_percent": (38.35122851, 30.7056252), "MCV_fL": (83.94129577, 7.23006416), "RDW_percent": (15.78089656, 2.57053719),
 "ALKP_U_L": (127.20044033, 65.1220967), "WBC_10_9_L": (9.01644525, 2.01659048), "ChronicAge": (51.47953943, 16.74907911)}

# ---- UI ----
ui = (ROOT / UI).read_text(encoding="utf-8").splitlines()
ui_fields = {}
for i, l in enumerate(ui, 1):
    if re.match(r"\s*(const (CORE|EXTRA) = \[)?\s*\['", l) and ("CORE" in l or "EXTRA" in l or l.strip().startswith("['")):
        for k, lab, u, v in re.findall(r"\['(\w+)', '([^']+)', '([^']+)', ([\d.]+)\]", l):
            if 268 <= i <= 280: ui_fields[k] = dict(line=i, label=lab, unit=u, core=i <= 272)

CONV = {
 "creatinine": ("mg/dL", {"umol/L": {"factor": 88.42, "op": "multiply", "from": "mg/dL", "note": "used in combined/static/index.html:312"}}),
 "fasting_blood_sugar": ("mg/dL", {"mmol/L": {"factor": 18.016, "op": "divide", "from": "mg/dL", "note": "used in combined/static/index.html:312"}}),
 "albumin": ("g/dL", {"g/L": {"factor": 10, "op": "multiply", "from": "g/dL", "note": "used in combined/static/index.html:312"}}),
 "total_protein": ("g/dL", {"g/L": {"factor": 10, "op": "multiply", "from": "g/dL"}}),
 "globulin": ("g/dL", {"g/L": {"factor": 10, "op": "multiply", "from": "g/dL"}}),
 "hemoglobin": ("g/dL", {"g/L": {"factor": 10, "op": "multiply", "from": "g/dL"}}),
 "hs_crp": ("mg/L", {"mg/dL": {"factor": 10, "op": "divide", "from": "mg/L", "note": "used in combined/static/index.html:311 (CRP_LN_DIVISOR); whether model training data were truly mg/dL needs validation"}}),
 "wbc": ("10^3/uL", {"10^9/L": {"factor": 1, "op": "multiply", "from": "10^3/uL", "note": "numerically identical"}}),
}
NOTES = {
 "hs_crp": "Insight API/UI use hs-CRP mg/L; bioage_v2 expects CRP mg/dL; bioage_xgb expects ln(CRP mg/dL) per field description. bioage_v2 scaler mean for CRP_mg_dL = 4.52 (SD 4.33): implausibly high if truly mg/dL (would be ~45 mg/L population mean) -> training data may actually be mg/L; UI /10 conversion may be wrong.",
 "lymphocytes": "bioage_v2 scaler Lymphocyte_percent mean 38.35, SD 30.71 - SD unusually large for a percentage; training data units should be checked.",
 "fasting_blood_sugar": "Insight field is fasting glucose in mg/dL; models use glucose mmol/L (not explicitly 'fasting'). bioage_v2 scaler mean 7.09 mmol/L.",
 "albumin": "Insight g/dL (age-stratified range); both bioage models g/L.",
 "creatinine": "Insight mg/dL; both bioage models umol/L. Pediatric 'children' stratum unreachable via get_reference (gender filter).",
 "wbc": "Insight 10^3/uL; bioage_v2 10^9/L (numerically equal).",
 "hb1ac": "Field name 'hb1ac' is a misspelling of HbA1c.",
 "ld": "Field 'ld' represents LDH.",
 "apo_a1": "Unit umol/L is unusual for ApoA1 (commonly mg/dL or g/L); default 60 and range 37.1-72.1 umol/L - verify.",
 "selenium": "Range 460-1430 ug/L and default 500 ug/L look high vs common serum selenium units; verify unit (possibly nmol/L).",
 "anca": "Schema description says IU/mL but ref unit is 'titer' with range '<1:20' (not numerically comparable to a float).",
 "anti_ena": "Schema description says titer; ref unit is 'index'.",
 "ana": "Float input but reference '<1:80' titer; not numerically comparable.",
 "allergy_panel": "Not a single biomarker; float input for a multi-allergen panel; reference 'lab-specific'.",
 "magnesium": "Placed in Liver Function schema section but prompt lists it under Mineral and Bone Health.",
 "amylase": "Placed in Kidney Function section in repo (pancreatic enzyme).", "lipase": "Placed in Kidney Function section in repo (pancreatic enzyme).",
 "serum_osmolality": "Range 240-321 mmol/kg is very wide; verify.",
 "estrogen": "Field 'estrogen' described as Estrogen / Estradiol; ranges female-only.",
 "progesterone": "Female-only, phase-specific ranges; no male range.",
 "psa": "Male-only range.", "chronological_age": "Covariate, not a biomarker. bioage_xgb types it int.",
}
DIS = {  # conservative: (condition, relationship)
 "creatinine": [("Chronic kidney disease", "descriptive marker"), ("Biological aging (PhenoAge-style)", "model feature")],
 "egfr": [("Chronic kidney disease", "used in validated score (KDIGO staging uses eGFR)")], "urea": [("Kidney dysfunction", "descriptive marker")],
 "uric_acid": [("Gout / hyperuricemia", "descriptive marker")], "sodium": [("Hyponatremia / hypernatremia", "descriptive marker")],
 "potassium": [("Hypokalemia / hyperkalemia", "descriptive marker")], "calcium": [("Hypercalcemia / hypocalcemia", "descriptive marker")],
 "amylase": [("Pancreatitis", "descriptive marker")], "lipase": [("Pancreatitis", "descriptive marker")],
 "albumin": [("Liver disease", "descriptive marker"), ("Malnutrition", "descriptive marker"), ("Biological aging (PhenoAge-style)", "model feature")],
 "fasting_blood_sugar": [("Diabetes mellitus", "descriptive marker (diagnostic criteria use fasting glucose)"), ("Prediabetes", "descriptive marker"), ("Biological aging (PhenoAge-style)", "model feature")],
 "hb1ac": [("Diabetes mellitus", "descriptive marker (diagnostic criteria use HbA1c)"), ("Prediabetes", "descriptive marker")],
 "insulin": [("Insulin resistance", "descriptive marker")], "homa_ir": [("Insulin resistance", "used in validated score (HOMA-IR is itself the score)")],
 "c_peptide": [("Diabetes mellitus (beta-cell function)", "descriptive marker")],
 "total_cholesterol": [("Dyslipidemia", "descriptive marker"), ("Atherosclerotic cardiovascular disease risk", "used in validated score (e.g. pooled cohort equations)")],
 "hdl": [("Dyslipidemia", "descriptive marker"), ("Atherosclerotic cardiovascular disease risk", "used in validated score (e.g. pooled cohort equations)")],
 "ldl": [("Dyslipidemia", "descriptive marker"), ("Atherosclerotic cardiovascular disease risk", "descriptive marker")],
 "triglycerides": [("Hypertriglyceridemia", "descriptive marker")], "apo_b": [("Atherosclerotic cardiovascular disease risk", "descriptive marker")],
 "alt": [("Liver injury", "descriptive marker")], "ast": [("Liver injury", "descriptive marker"), ("Liver fibrosis", "used in validated score (FIB-4, APRI)")],
 "alp": [("Cholestatic liver disease", "descriptive marker"), ("Bone disorders", "descriptive marker"), ("Biological aging (PhenoAge-style)", "model feature")],
 "ggt": [("Cholestasis / alcohol-related liver injury", "descriptive marker")], "total_bilirubin": [("Hyperbilirubinemia / jaundice", "descriptive marker")],
 "ammonia": [("Hepatic encephalopathy", "descriptive marker")],
 "hs_crp": [("Systemic inflammation", "descriptive marker"), ("Cardiovascular risk", "descriptive marker"), ("Biological aging (PhenoAge-style)", "model feature")],
 "ck_mb": [("Myocardial injury", "descriptive marker")], "ck": [("Muscle injury", "descriptive marker")], "homocysteine": [("Cardiovascular risk", "descriptive marker")],
 "nt_probnp": [("Heart failure", "descriptive marker")],
 "hemoglobin": [("Anemia", "descriptive marker")], "mcv": [("Anemia (micro/macrocytic classification)", "descriptive marker"), ("Biological aging (PhenoAge-style)", "model feature")],
 "rdw": [("Anemia", "descriptive marker"), ("Biological aging (PhenoAge-style)", "model feature")],
 "wbc": [("Infection / inflammation", "descriptive marker"), ("Biological aging (PhenoAge-style)", "model feature")],
 "lymphocytes": [("Immune status", "descriptive marker"), ("Biological aging (PhenoAge-style)", "model feature")],
 "platelet_count": [("Liver fibrosis", "used in validated score (FIB-4, APRI)")],
 "iron": [("Iron deficiency / overload", "descriptive marker")], "ferritin": [("Iron deficiency / overload", "descriptive marker")], "tibc": [("Iron deficiency", "descriptive marker")],
 "transferrin_saturation": [("Iron overload / deficiency", "descriptive marker")],
 "vitamin_d": [("Vitamin D deficiency", "descriptive marker")], "vitamin_b12": [("Vitamin B12 deficiency", "descriptive marker")], "folate": [("Folate deficiency", "descriptive marker")],
 "tsh": [("Hypothyroidism / hyperthyroidism", "descriptive marker")], "free_t4": [("Hypothyroidism / hyperthyroidism", "descriptive marker")],
 "free_t3": [("Hyperthyroidism", "descriptive marker")], "tpo_ab": [("Autoimmune thyroiditis", "descriptive marker")], "tg_ab": [("Autoimmune thyroiditis", "descriptive marker")],
 "cortisol": [("Adrenal insufficiency / Cushing syndrome", "descriptive marker")], "acth": [("Adrenal / pituitary disorders", "descriptive marker")],
 "total_testosterone": [("Hypogonadism (male)", "descriptive marker")], "lh": [("Gonadal / pituitary disorders", "descriptive marker")], "fsh": [("Menopause / gonadal failure", "descriptive marker")],
 "psa": [("Prostate cancer", "descriptive only, not diagnostic")], "cea": [("Colorectal cancer (monitoring)", "descriptive only, not diagnostic")],
 "ca125": [("Ovarian cancer (monitoring)", "descriptive only, not diagnostic")], "ca15_3": [("Breast cancer (monitoring)", "descriptive only, not diagnostic")],
 "ca19_9": [("Pancreatic cancer (monitoring)", "descriptive only, not diagnostic")], "afp": [("Hepatocellular carcinoma / germ cell tumors", "descriptive only, not diagnostic")],
 "calcitonin": [("Medullary thyroid carcinoma", "descriptive only, not diagnostic")], "he4": [("Ovarian cancer", "descriptive only, not diagnostic")],
 "roma_score": [("Ovarian cancer risk", "used in validated score (ROMA) - descriptive only, not diagnostic")],
 "ana": [("Systemic autoimmune disease (e.g. SLE)", "descriptive marker")], "dsdna": [("Systemic lupus erythematosus", "descriptive marker")],
 "sm_antibodies": [("Systemic lupus erythematosus", "descriptive marker")], "anti_ccp": [("Rheumatoid arthritis", "descriptive marker")],
 "anca": [("ANCA-associated vasculitis", "descriptive marker")], "ssa_ssb": [("Sjogren syndrome / SLE", "descriptive marker")], "rnp": [("Mixed connective tissue disease", "descriptive marker")],
 "ige": [("Allergic / atopic disease", "descriptive marker")], "il6": [("Systemic inflammation", "descriptive marker")],
 "lead": [("Lead toxicity", "descriptive marker")], "mercury": [("Mercury toxicity", "descriptive marker")], "pth": [("Hyperparathyroidism", "descriptive marker")],
 "chronological_age": [("Biological aging", "model feature")],
}
STD_PANEL = {"CBC": ("Hematology", "wbc hemoglobin mcv rdw lymphocytes hematocrit rbc_count mch mchc platelet_count neutrophils monocytes eosinophils basophils"),
 "LFT": ("Gastroenterology & Hepatology", "alt ast alp ggt total_bilirubin direct_bilirubin albumin total_protein"),
 "KFT/BMP": ("Nephrology", "urea creatinine egfr sodium potassium chloride bicarbonate"),
 "Lipid panel": ("Cardiology", "total_cholesterol ldl hdl triglycerides non_hdl_cholesterol"),
 "Thyroid panel": ("Endocrinology", "tsh free_t4 free_t3"),
 "Pancreatic enzymes": ("Gastroenterology & Hepatology", "amylase lipase")}

# ---------- assemble ----------
ids = []
for k in schema:
    if k not in DEMOGRAPHIC: ids.append(k)
for k in ref:
    if k not in ids: ids.append(k)
for sec, mem in PROMPT_MEMBERS.items():
    for m in mem:
        if m not in ids: ids.append(m)
ids.append("chronological_age")

B = {}
for bid in ids:
    name, abbr, alias = NAMES[bid]
    b = dict(id=bid, name=name, abbr=abbr, aliases=[a for a in alias.split("|") if a], names=[], sources=[], units=[], ranges=[],
             models=[], req=[], groups=[], prompt_only=False, ui=None)
    if bid in schema:
        s = schema[bid]; b["names"].append(bid); b["sources"].append(f"{INS}:{s['line']}")
        u = desc_unit(s["desc"]);  b["units"].append((u, "llm_insight schema")) if u else None
        b["desc"] = s["desc"]; b["groups"].append((SECTION_KEY[s["section"]], f"BiomarkerRequest section '{s['section']}' ({INS}:{s['line']})"))
    if bid in ref:
        r = ref[bid]; b["sources"].append(f"{INS}:{r['line']}")
        for e in r["entries"]:
            b["ranges"].append(dict(source=f"{INS}:{r['line']}", raw=e["range"], unit=e.get("unit", ""), sex=e["gender"], age_min=e["age_min"], age_max=e["age_max"], note=e.get("note", "")))
            if e.get("unit"): b["units"].append((e["unit"], "llm_insight ref"))
    for sec, mem in PROMPT_MEMBERS.items():
        if bid in mem:
            b["groups"].append((sec, f"system prompt section '{DISPLAY[sec]}' ({INS}:{PROMPT_LINE[sec]+1})"))
            if bid not in schema and bid not in ref:
                b["prompt_only"] = True
                if f"{INS}:{PROMPT_LINE[sec]+1}" not in b["sources"]: b["sources"].append(f"{INS}:{PROMPT_LINE[sec]+1}")
                sp = PROMPT_SPELL.get(bid)
                if sp and sp not in b["names"]: b["names"].append(sp)
    if bid in ui_fields:
        f = ui_fields[bid]; b["ui"] = f; b["sources"].append(f"{UI}:{f['line']}"); b["units"].append((f["unit"], "combined UI"))
        if f["label"] not in b["names"]: b["names"].append(f["label"])
    if bid in schema or bid in ref: b["models"].append("llm_insight")
    for mid, m in MODELS.items():
        for idx, (cid, feat, unit, tr, ln) in enumerate(m["features"]):
            if cid == bid:
                b["models"].append(mid); b["req"].append(mid)
                b["names"].append(feat)
                if mid == "bioage_v2": b["names"].append(V2_API[bid]); b["sources"].append(f"{V2F}:{ln}"); b["sources"].append("Biological_age/scaler.pkl:feature_names_in_")
                else: b["sources"].append(f"{XGBF}:{ln}"); b["sources"].append("Biological_Age_Prediction/xgb_model_reg.pkl:feature_names_in_")
                b["units"].append((unit, mid))
    B[bid] = b
# ProWellChatDoc qualitative mentions
B["total_cholesterol"]["sources"].append("ProWellChatDoc/app.py:286"); B["total_cholesterol"]["names"].append("cholesterol_issue (qualitative risk flag)")
B["chronological_age"]["names"].insert(0, "age"); B["chronological_age"]["sources"].insert(0, f"{INS}:41")

def norm_unit(u):
    u = u.lower().replace("µ", "u").replace("μ", "u").replace("²", "2").replace("x", "").replace("×", "").replace(" ", "")
    u = re.sub(r"\(.*?\)", "", u)
    return u.strip()
def parse_range(raw):
    r = raw.replace(" ", "")
    m = re.match(r"^([\d.]+)-([\d.]+)$", r)
    if m: return float(m.group(1)), float(m.group(2))
    m = re.match(r"^<=?([\d.]+)$", r)
    if m: return None, float(m.group(1))
    m = re.match(r"^>=?([\d.]+)$", r)
    if m: return float(m.group(1)), None
    return None, None

now = datetime.datetime.now().isoformat(timespec="seconds")
inv_rows, reg = [], []
dept_rows, dis_rows, map_rows = [], [], []
for bid, b in B.items():
    units = []
    for u, s in b["units"]:
        if u and (u, s) not in units: units.append((u, s))
    distinct = sorted({norm_unit(u) for u, _ in units if "not stated" not in u and "int" not in u and "ln(" not in u})
    is_cov = bid == "chronological_age"
    no_unit = not units and not is_cov
    no_range = not b["ranges"] and not is_cov
    flags = dict(prompt_only=b["prompt_only"], no_unit_in_repo=no_unit, no_range_in_repo=no_range,
                 unit_inconsistency=len(distinct) > 1, covariate=is_cov, note=NOTES.get(bid, ""))
    nmv = no_unit or no_range or flags["unit_inconsistency"] or bid in NOTES
    flags["needs_medical_validation"] = bool(nmv)
    dup = []
    if len(b["models"]) > 1: dup.append("defined separately in: " + ", ".join(sorted(set(b["models"]))))
    if b["ui"]: dup.append("UI form field")
    # specialties
    specs = []
    for g, ev in b["groups"]:
        sp, sub = SPEC[g]
        dept_rows.append([bid, sp, sub, "repo_evidence", f"{g}: {ev}"])
        if sp not in specs: specs.append(sp)
    for panel, (sp, mem) in STD_PANEL.items():
        if bid in mem.split():
            dept_rows.append([bid, sp, panel, "standard_clinical_panel", f"member of standard {panel}"])
            if sp not in specs: specs.append(sp)
    if any(m.startswith("bioage") for m in b["models"]):
        dept_rows.append([bid, "Preventive & Longevity Medicine", "Biological age (PhenoAge-style)", "repo_evidence", "feature of bioage_xgb and bioage_v2 models"])
        specs.append("Preventive & Longevity Medicine")
    conds = []
    for c, rel in DIS.get(bid, []):
        basis = "repo_evidence" if rel == "model feature" else "standard_clinical_knowledge"
        ev = "feature in " + "/".join(m for m in b["models"] if m.startswith("bioage")) if rel == "model feature" else "general clinical association; not encoded in repo logic"
        dis_rows.append([bid, c, rel, basis, ev]); conds.append(c)
    rr_text = " ; ".join(f"{r['sex']} {r['age_min']}-{r['age_max']}y: {r['raw']} {r['unit']}".strip() + (f" ({r['note']})" if r["note"] else "") for r in b["ranges"])
    if bid in ("albumin", "creatinine", "fasting_blood_sugar", "hs_crp", "lymphocytes", "mcv", "rdw", "alp", "wbc", "chronological_age"):
        f = [x for x in MODELS["bioage_v2"]["features"] if x[0] == bid][0][1]
        rr_text += f" ; [bioage_v2 training scaler mean={SCALER[f][0]:.4g}, SD={SCALER[f][1]:.4g} {f} - NOT a reference range]"
    currently_used = "Y" if (b["models"] or b["ui"]) and not b["prompt_only"] else "N (named in LLM prompt text only)"
    inv_rows.append([bid, b["name"], " | ".join(dict.fromkeys(b["names"])), b["abbr"], " | ".join(b["aliases"]), " | ".join(dict.fromkeys(b["sources"])),
        " | ".join(f"{u} [{s}]" for u, s in units), rr_text.strip(" ;"), " | ".join(dict.fromkeys(b["models"])),
        ("Y: " + ", ".join(b["req"])) if b["req"] else "N", "Y (llm_insight field has default; optional in UI)" if (bid in schema and not b["req"]) else ("N" if b["req"] else ("Y" if not b["prompt_only"] else "n/a")),
        ("Y: " + "; ".join(dup)) if dup else "N", currently_used, " | ".join(dict.fromkeys(specs)), " | ".join(conds), "Y" if nmv else "N",
        "; ".join(x for x in [NOTES.get(bid, ""), "prompt-only mention; no schema field, unit or range" if b["prompt_only"] else ""] if x)])
    canon = CONV.get(bid, (None, {}))
    canonical_unit = canon[0] or (b["ranges"][0]["unit"] if b["ranges"] and b["ranges"][0]["unit"] else (units[0][0] if units else ""))
    rr = []
    for r in b["ranges"]:
        lo, hi = parse_range(r["raw"])
        rr.append(dict(source=r["source"], raw=r["raw"], low=lo, high=hi, unit=r["unit"], sex=r["sex"], age_min=r["age_min"], age_max=r["age_max"], note=r["note"]))
    reg.append(dict(id=bid, name=b["name"], abbreviations=[a for a in b["abbr"].split("|") if a], aliases=list(dict.fromkeys(b["aliases"] + b["names"])),
        units=dict(canonical=canonical_unit, accepted=list(dict.fromkeys(u for u, _ in units)), conversions=canon[1]),
        reference_ranges=rr, sources=list(dict.fromkeys(b["sources"])), models=list(dict.fromkeys(b["models"])), required_by=b["req"],
        specialties=list(dict.fromkeys(specs)), conditions=conds, flags=flags))
for mid, m in MODELS.items():
    for idx, (cid, feat, unit, tr, ln) in enumerate(m["features"]):
        map_rows.append([cid, mid, feat, idx, unit, tr or "none", "Y", f"{m['file']}:{ln}"])
for bid, b in B.items():
    if "llm_insight" in b["models"]:
        idx = list(schema).index(bid) if bid in schema else ""
        map_rows.append([bid, "llm_insight", bid, idx, desc_unit(schema[bid]["desc"]) if bid in schema else "", "none (raw value + reference JSON sent to LLM)", "N (pydantic default substituted)", f"{INS}:{schema[bid]['line'] if bid in schema else ref[bid]['line']}"])

def wcsv(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
wcsv("COMPLETE_BIOMARKER_INVENTORY.csv", ["canonical_id", "canonical_name", "existing_names", "abbreviations", "aliases", "source_files", "units_found", "reference_ranges_found",
    "used_by_models", "required_by_model", "optional", "duplicated", "currently_used", "specialty_associations", "disease_associations", "needs_medical_validation", "notes"], inv_rows)
wcsv("BIOMARKER_MODEL_MAPPING.csv", ["biomarker_id", "model_id", "model_feature_name", "feature_index", "unit_expected_by_model", "transform", "required", "source"], map_rows)
wcsv("BIOMARKER_DEPARTMENT_MAPPING.csv", ["biomarker_id", "specialty", "subspecialty", "basis", "evidence"], dept_rows)
wcsv("BIOMARKER_DISEASE_MAPPING.csv", ["biomarker_id", "condition", "relationship", "basis", "evidence"], dis_rows)
json.dump(dict(version="0.1.0", generated_at=now, generator="extracted from repository sources; see sources[] per biomarker",
    models={"bioage_xgb": "Biological_Age_Prediction/xgb_model_reg.pkl (XGBRegressor, 10 features)", "bioage_v2": "Biological_age/model.pkl (LinearRegression) + scaler.pkl (StandardScaler, 10 features)",
            "llm_insight": "LLMSMedicalnsightAPIWithJSONRefRanges/app.py BiomarkerRequest -> gpt-4o-mini"},
    biomarkers=reg), open(OUT / "BIOMARKER_REGISTRY.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)

# stats for summary
bm = [r for r in reg if not r["flags"]["covariate"]]
stats = dict(total=len(bm), schema=len([k for k in schema if k not in DEMOGRAPHIC]), ref=len(ref), prompt_only=sum(r["flags"]["prompt_only"] for r in bm),
    used_models=sum(bool(r["models"]) for r in bm), bioage=sum(any(m.startswith("bioage") for m in r["models"]) for r in bm),
    unused=sum(not r["models"] for r in bm), no_unit=sum(r["flags"]["no_unit_in_repo"] for r in bm), no_range=sum(r["flags"]["no_range_in_repo"] for r in bm),
    unit_incons=[r["id"] for r in bm if r["flags"]["unit_inconsistency"]], multi_dept=sum(len(r["specialties"]) > 1 for r in bm),
    dup=sum(len(r["models"]) > 1 for r in bm), nmv=sum(r["flags"]["needs_medical_validation"] for r in bm), ui=len(ui_fields))
spec_counts = {}
for r in bm:
    for s in r["specialties"]: spec_counts[s] = spec_counts.get(s, 0) + 1
stats["spec_counts"] = dict(sorted(spec_counts.items(), key=lambda x: -x[1]))
stats["schema_not_in_ref"] = [k for k in schema if k not in DEMOGRAPHIC and k not in ref]; stats["ref_not_in_schema"] = [k for k in ref if k not in schema]
stats["rows"] = dict(dept=len(dept_rows), dis=len(dis_rows), map=len(map_rows))
print(json.dumps(stats, indent=1))
