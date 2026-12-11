import math
import os
import tempfile

os.environ["MEDAI_DATA_DIR"] = tempfile.mkdtemp(prefix="medai_test_")

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from medai.core import eligibility, formulas, registry, routing, store
import medai.api as api

app = FastAPI()
app.include_router(api.router)
client = TestClient(app)

BIO = [("albumin", 4.4, "g/dL"), ("creatinine", 0.9, "mg/dL"), ("fasting_blood_sugar", 90, "mg/dL"),
       ("hs_crp", 1.0, "mg/L"), ("lymphocytes", 30, "%"), ("mcv", 90, "fL"), ("rdw", 13, "%"),
       ("alp", 70, "U/L"), ("wbc", 6, "10^3/uL")]


def obs(b, v, u, status="confirmed"):
    return {"biomarker_id": b, "value": v, "unit": u, "status": status, "collected_at": "2026-12-01",
            "source": {"type": "manual" if status == "confirmed" else "document"}}


def test_alias_resolution():
    assert registry.resolve_alias("Creatinine_umolL") == "creatinine"
    assert registry.resolve_alias("  hs-CRP ") == "hs_crp"
    assert registry.resolve_alias("Albumin (serum)") == "albumin"
    assert registry.resolve_alias("BUN") is None  # 'related, not identical' alias must not map
    assert registry.resolve_alias("nonsense marker") is None


def test_conversions():
    assert registry.convert("creatinine", 88.42, "umol/L") == (1.0, "mg/dL")
    assert registry.convert("albumin", 42, "g/L") == (4.2, "g/dL")
    assert registry.convert("hs_crp", 0.3, "mg/dL") == (3.0, "mg/L")
    assert abs(registry.convert("fasting_blood_sugar", 5, "mmol/L")[0] - 90.08) < 1e-6
    assert registry.convert("albumin", 4, "furlongs") is None  # no invented conversions
    assert registry.convert_units("wbc", 6, "10^3/uL", "10^9/L") == 6


def test_phenoage_hand_computed():
    # Hand computation of the Levine 2018 equations for: alb 44 g/L, creat 80 umol/L, glu 5.0 mmol/L,
    # CRP 1.0 mg/L (=0.1 mg/dL), lymph 30%, MCV 90, RDW 13, ALP 70, WBC 6, age 50.
    xb = (-19.907 - 0.0336 * 44 + 0.0095 * 80 + 0.1953 * 5.0 + 0.0954 * math.log(0.1) - 0.0120 * 30
          + 0.0268 * 90 + 0.3306 * 13 + 0.00188 * 70 + 0.0554 * 6 + 0.0804 * 50)
    assert abs(xb - (-9.034767)) < 1e-5
    m = 1 - math.exp(-1.51714 * math.exp(xb) / 0.0076927)
    expected = 141.50225 + math.log(-0.00553 * math.log(1 - m)) / 0.090165
    r = formulas.phenoage_levine_2018(44, 80, 5.0, 1.0, 30, 90, 13, 70, 6, 50)
    assert abs(r["phenotypic_age_years"] - expected) < 0.02
    assert abs(r["phenotypic_age_years"] - 42.26) < 0.02


def test_egfr_known_values():
    # 50 y male, Scr 1.0 mg/dL -> 142*(1/0.9)^-1.2*0.9938^50 = 91.7 (NKF calculator: 92)
    assert formulas.egfr_ckdepi_2021(1.0, 50, "male")["egfr_ml_min_1_73m2"] == 91.7
    assert round(formulas.egfr_ckdepi_2021(0.7, 40, "female")["egfr_ml_min_1_73m2"]) == 112  # 142*0.9938^40*1.012


def _patient(age=50, sex="male"):
    p = store.create_patient("t")
    store.update_profile(p["patient_id"], {"age": age, "sex": sex})
    return p


def test_eligibility_missing_invalid_confirmed_only():
    pid = _patient()["patient_id"]
    aid = "gero.bioage.phenoage_levine_2018"
    store.add_observations(pid, [obs(*x) for x in BIO[:8]])  # wbc missing
    c = eligibility.check(pid, aid)
    assert not c["can_run"] and c["missing_required"] == ["wbc"]
    store.add_observations(pid, [obs("wbc", 6, "10^3/uL", status="extracted")])
    c = eligibility.check(pid, aid)
    assert not c["can_run"] and [n["biomarker_id"] for n in c["needs_confirmation"]] == ["wbc"]
    ext = [o for o in store.get_observations(pid, "extracted")][0]
    store.confirm_observations(pid, [ext["id"]])
    assert eligibility.check(pid, aid)["can_run"]
    # implausible glucose (entered as 5000 mg/dL) -> invalid, not run
    store.add_observations(pid, [{**obs("fasting_blood_sugar", 5000, "mg/dL"), "collected_at": "2026-12-05"}])
    c = eligibility.check(pid, aid)
    assert not c["can_run"] and c["invalid"][0]["biomarker_id"] == "fasting_blood_sugar"


def test_bioage_refuses_subsets_and_age_range():
    pid = _patient(age=50)["patient_id"]
    store.add_observations(pid, [obs(*x) for x in BIO if x[0] != "hs_crp"])
    with pytest.raises(routing.RoutingError) as e:
        routing.run(pid, "gero.bioage.bioage_xgb")
    assert e.value.status == 409
    store.add_observations(pid, [obs("hs_crp", 1.0, "mg/L")])
    store.update_profile(pid, {"age": 18})
    c = eligibility.check(pid, "gero.bioage.bioage_xgb")
    assert not c["can_run"] and c["invalid"][0]["biomarker_id"] == "age"


def test_phenoage_run_and_panel():
    pid = _patient(age=50)["patient_id"]
    store.add_observations(pid, [obs(*x) for x in BIO])
    r = routing.run(pid, "gero.bioage.phenoage_levine_2018")
    assert r["output_type"] == "biological_age" and r["result"]["phenotypic_age_years"] > 0
    assert store.get_assessment(pid, r["id"])["id"] == r["id"]
    p = routing.run(pid, "neph.kidney.kidney_function_panel")
    assert p["result"]["summary"]["present"] == 1
    e = routing.run(pid, "neph.ckd.egfr_ckdepi_2021")
    assert e["result"]["egfr_ml_min_1_73m2"] > 90
    with pytest.raises(routing.RoutingError):
        routing.run(pid, "onco.screening.cancer_detection")


def test_config_only_registry_biomarkers_and_unreviewed():
    for a in eligibility.list_assessments():
        assert a["clinical_review_status"] == "unreviewed"
        for b in a["required"] + a["optional"] + sum(a["alternatives"], []):
            assert registry.get_biomarker(b), b


def test_auth_isolation_http():
    a = client.post("/api/v2/patients", json={"display_name": "A"}).json()
    b = client.post("/api/v2/patients", json={"display_name": "B"}).json()
    ok = client.get(f"/api/v2/patients/{a['patient_id']}/profile", headers={"X-Patient-Token": a["token"]})
    assert ok.status_code == 200
    r = client.get(f"/api/v2/patients/{b['patient_id']}/profile", headers={"X-Patient-Token": a["token"]})
    assert r.status_code == 401
    assert client.get(f"/api/v2/patients/{b['patient_id']}/observations").status_code == 401
    assert client.get("/api/v2/patients/..%2F..%2Fetc/profile", headers={"X-Patient-Token": a["token"]}).status_code == 404
    assert client.get("/api/v2/patients/p_zzzzzzzzzzzz/profile", headers={"X-Patient-Token": a["token"]}).status_code == 404
    # token stored hashed only
    import json, pathlib
    auth = json.loads((store.DATA_DIR / "patients" / a["patient_id"] / "auth.json").read_text())
    assert a["token"] not in json.dumps(auth)
