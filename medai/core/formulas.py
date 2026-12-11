"""Deterministic, published clinical formulas. Pure functions; inputs in the units stated.

Each formula exposes FORMULAS[ref] = {fn, version, citation, inputs{name: unit}, output_unit}.
"""
from __future__ import annotations

import math

# --------------------------------------------------------------------------------------------
# Levine ME et al. "An epigenetic biomarker of aging for lifespan and healthspan."
# Aging (Albany NY) 2018;10(4):573-591. doi:10.18632/aging.101414  (Phenotypic Age, Table 1 /
# Supplementary). Coefficients from the Gompertz proportional-hazards model trained on NHANES III.
# CRP CONVENTION: the published model uses ln(CRP) with CRP in mg/dL (Levine 2018 Table 1:
# "C-reactive protein (log) mg/dL"). Lab hs-CRP in mg/L must therefore be divided by 10 before ln.
# WBC in 1000 cells/uL (= 10^9/L). Albumin g/L, creatinine umol/L, glucose mmol/L, ALP U/L.
# --------------------------------------------------------------------------------------------
PHENOAGE_COEF = {
    "intercept": -19.907,
    "albumin_gL": -0.0336,
    "creatinine_umolL": 0.0095,
    "glucose_mmolL": 0.1953,
    "ln_crp_mgdL": 0.0954,
    "lymphocyte_pct": -0.0120,
    "mcv_fL": 0.0268,
    "rdw_pct": 0.3306,
    "alp_UL": 0.00188,
    "wbc_10e9L": 0.0554,
    "age_years": 0.0804,
}
PHENOAGE_GAMMA = 0.0076927
PHENOAGE_T_MONTHS = 120.0  # 10-year mortality horizon


def phenoage_levine_2018(albumin_gL, creatinine_umolL, glucose_mmolL, crp_mgL, lymphocyte_pct, mcv_fL,
                         rdw_pct, alp_UL, wbc_10e9L, age_years) -> dict:
    if crp_mgL is None or crp_mgL <= 0:
        raise ValueError("CRP must be > 0 for ln()")
    crp_mgdL = crp_mgL / 10.0
    c = PHENOAGE_COEF
    xb = (c["intercept"] + c["albumin_gL"] * albumin_gL + c["creatinine_umolL"] * creatinine_umolL
          + c["glucose_mmolL"] * glucose_mmolL + c["ln_crp_mgdL"] * math.log(crp_mgdL)
          + c["lymphocyte_pct"] * lymphocyte_pct + c["mcv_fL"] * mcv_fL + c["rdw_pct"] * rdw_pct
          + c["alp_UL"] * alp_UL + c["wbc_10e9L"] * wbc_10e9L + c["age_years"] * age_years)
    # 10-year mortality score (Gompertz CDF): M = 1 - exp(-exp(xb) * (exp(120*g) - 1) / g)
    mort = 1.0 - math.exp(-math.exp(xb) * (math.exp(PHENOAGE_T_MONTHS * PHENOAGE_GAMMA) - 1.0) / PHENOAGE_GAMMA)
    if mort >= 1.0:
        raise ValueError("mortality score saturated; inputs out of model range")
    pheno = 141.50225 + math.log(-0.00553 * math.log(1.0 - mort)) / 0.090165
    return {"phenotypic_age_years": round(pheno, 2), "age_acceleration_years": round(pheno - age_years, 2),
            "linear_predictor_xb": round(xb, 6), "mortality_score_10y": round(mort, 6),
            "crp_mgdL_used": round(crp_mgdL, 6)}


# --------------------------------------------------------------------------------------------
# Inker LA et al. "New Creatinine- and Cystatin C-Based Equations to Estimate GFR without Race."
# N Engl J Med 2021;385:1737-1749. doi:10.1056/NEJMoa2102953 (CKD-EPI 2021 creatinine, race-free)
# eGFR = 142 * min(Scr/k,1)^a * max(Scr/k,1)^-1.200 * 0.9938^age * 1.012[female]
# k = 0.7 (F) / 0.9 (M); a = -0.241 (F) / -0.302 (M). Scr in mg/dL. Adults (>=18).
# --------------------------------------------------------------------------------------------
def egfr_ckdepi_2021(creatinine_mgdL, age_years, sex) -> dict:
    if sex not in ("male", "female"):
        raise ValueError("sex required (male|female)")
    k, a = (0.7, -0.241) if sex == "female" else (0.9, -0.302)
    r = creatinine_mgdL / k
    e = 142.0 * min(r, 1.0) ** a * max(r, 1.0) ** -1.200 * 0.9938 ** age_years * (1.012 if sex == "female" else 1.0)
    e = round(e, 1)
    stage = ("G1" if e >= 90 else "G2" if e >= 60 else "G3a" if e >= 45 else "G3b" if e >= 30
             else "G4" if e >= 15 else "G5")
    return {"egfr_ml_min_1_73m2": e, "kdigo_gfr_category": stage}


# --------------------------------------------------------------------------------------------
# Matthews DR et al. "Homeostasis model assessment: insulin resistance and beta-cell function from
# fasting plasma glucose and insulin concentrations in man." Diabetologia 1985;28:412-419.
# HOMA-IR = fasting glucose (mg/dL) * fasting insulin (uIU/mL) / 405  (== mmol/L * uIU/mL / 22.5)
# --------------------------------------------------------------------------------------------
def homa_ir_matthews_1985(glucose_mgdL, insulin_uIUmL) -> dict:
    return {"homa_ir": round(glucose_mgdL * insulin_uIUmL / 405.0, 2)}


FORMULAS = {
    "phenoage_levine_2018": {
        "fn": phenoage_levine_2018, "version": "levine2018-v1",
        "citation": "Levine ME et al. Aging (Albany NY) 2018;10(4):573-591. doi:10.18632/aging.101414",
        "inputs": {"albumin_gL": ("albumin", "g/L"), "creatinine_umolL": ("creatinine", "umol/L"),
                   "glucose_mmolL": ("fasting_blood_sugar", "mmol/L"), "crp_mgL": ("hs_crp", "mg/L"),
                   "lymphocyte_pct": ("lymphocytes", "%"), "mcv_fL": ("mcv", "fL"), "rdw_pct": ("rdw", "%"),
                   "alp_UL": ("alp", "U/L"), "wbc_10e9L": ("wbc", "10^9/L"), "age_years": ("age", "years")},
    },
    "egfr_ckdepi_2021": {
        "fn": egfr_ckdepi_2021, "version": "ckdepi2021-cr",
        "citation": "Inker LA et al. N Engl J Med 2021;385:1737-1749. doi:10.1056/NEJMoa2102953",
        "inputs": {"creatinine_mgdL": ("creatinine", "mg/dL"), "age_years": ("age", "years"), "sex": ("sex", None)},
    },
    "homa_ir_matthews_1985": {
        "fn": homa_ir_matthews_1985, "version": "homa1-ir",
        "citation": "Matthews DR et al. Diabetologia 1985;28(7):412-419. doi:10.1007/BF00280883",
        "inputs": {"glucose_mgdL": ("fasting_blood_sugar", "mg/dL"), "insulin_uIUmL": ("insulin", "uIU/mL")},
    },
}
