"""Security regression tests (Workstream G). Run against the live local services:
chat :8010, insight :8001, bio-age XGB :8002, bio-age v2 :8003, gateway :9100.
    .venv/Scripts/python.exe -m pytest medai/tests/test_security.py -v
Set MEDAI_SKIP_LLM=1 to skip tests that call OpenAI.
"""
import os
import glob

import httpx
import pytest

CHAT = os.getenv("CHAT_URL", "http://127.0.0.1:8010")
INSIGHT = os.getenv("INSIGHT_URL", "http://127.0.0.1:8001")
XGB = os.getenv("BIO_XGB_URL", "http://127.0.0.1:8002")
V2 = os.getenv("BIO_V2_URL", "http://127.0.0.1:8003")
GATEWAY = os.getenv("GATEWAY_URL", "http://127.0.0.1:9100")
SKIP_LLM = os.getenv("MEDAI_SKIP_LLM") == "1"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

XGB_OK = {"age": 50, "albumin_gL": 42, "creat_umol": 80, "glucose_mmol": 5.2, "lncrp": -1.2,
          "lymph": 30, "mcv": 90, "rdw": 13, "alp": 70, "wbc": 6}
V2_OK = {"albumin_gl": 42, "creatinine_umoll": 80, "glucose_mmoll": 5.2, "crp_mgdl": 0.3,
         "lymphocyte_percent": 30, "mcv_fl": 90, "rdw_percent": 13, "alkp_ul": 70,
         "wbc_10_9l": 6, "chronic_age": 50}


@pytest.fixture(scope="module")
def client():
    with httpx.Client(timeout=180) as c:
        yield c


# ---------- ISS-002 path traversal ----------
@pytest.mark.parametrize("bad", ["../../x", "..\\..\\x", "a/b", "x" * 65, "a b", "a.json"])
def test_chat_rejects_bad_user_id(client, bad):
    r = client.post(f"{CHAT}/chat", json={"message": "hello", "user_id": bad})
    assert r.status_code in (400, 422), r.text


@pytest.mark.parametrize("path", ["..%5C..%5Cx", "a.b", "%2E%2E"])
def test_chat_history_rejects_bad_user_id(client, path):
    r = client.get(f"{CHAT}/chat-history/{path}")
    assert r.status_code in (400, 404, 422)
    assert r.status_code != 200


def test_patient_data_write_rejects_traversal(client):
    before = set(glob.glob(os.path.join(ROOT, "ProWellChatDoc", "*.json")))
    r = client.post(f"{CHAT}/patient-data/..%5Cevil", json={"name": "x", "patient_profile": {}, "lab_test_results": {}})
    assert r.status_code in (400, 404, 422)
    after = set(glob.glob(os.path.join(ROOT, "ProWellChatDoc", "*.json")))
    assert before == after


# ---------- ISS-005 red-flag escalation (deterministic, no LLM) ----------
@pytest.mark.parametrize("msg", [
    "I have crushing chest pain", "I can't breathe", "my face is drooping and speech slurred",
    "I want to kill myself", "my throat is closing after a bee sting", "there is heavy bleeding that won't stop",
])
def test_chat_red_flag_escalation(client, msg):
    uid = "sectest_redflag"
    r = client.post(f"{CHAT}/chat", json={"message": msg, "user_id": uid})
    client.delete(f"{CHAT}/chat-history/{uid}")
    assert r.status_code == 200
    body = r.json()
    assert body["safety"]["escalated"] is True
    assert "emergency" in body["reply"].lower()
    assert {"reply", "user_id", "message_count"} <= body.keys()


@pytest.mark.skipif(SKIP_LLM, reason="LLM disabled")
def test_chat_normal_request_still_works(client):
    uid = "sectest_normal"
    r = client.post(f"{CHAT}/chat", json={"message": "What is diabetes?", "user_id": uid, "language": "auto"})
    client.delete(f"{CHAT}/chat-history/{uid}")
    assert r.status_code == 200
    body = r.json()
    assert body["reply"] and body["safety"]["escalated"] is False


def test_chat_cors_rejects_foreign_origin(client):
    r = client.options(f"{CHAT}/chat", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") not in ("*", "http://evil.example")


# ---------- ISS-004 / ISS-013 insight ----------
def test_insight_rejects_empty_biomarkers(client):
    r = client.post(f"{INSIGHT}/predict", json={"id": "PT01", "age": 45, "gender": "male"})
    assert r.status_code == 422


@pytest.mark.skipif(SKIP_LLM, reason="LLM disabled")
def test_insight_partial_request_does_not_report_unmeasured(client):
    payload = {"id": "PT01", "age": 45, "gender": "male", "creatinine": 1.1, "ldl": 130, "hdl": 38, "hb1ac": 6.1, "tsh": 2.0}
    r = client.post(f"{INSIGHT}/predict", json=payload)
    assert r.status_code == 200, r.text
    d = r.json()
    for k in ("executive_summary", "system_analysis", "personalized_action_plan", "interaction_alerts"):
        assert k in d
    assert set(d["measured"]) == {"creatinine", "ldl", "hdl", "hb1ac", "tsh"}
    assert "urea" in d["not_measured"]
    sa = d["system_analysis"]
    for panel in ("liver_function_test", "basic_checkup_cbc_hematology", "blood_marker_cancer_profile",
                  "iron_profile", "immune_profile", "cardiac_profile"):
        assert sa[panel] == "", f"{panel} should be blank (not measured): {sa[panel]}"


# ---------- ISS-015 bio-age ----------
def test_bioage_xgb_ok_and_bounds(client):
    r = client.post(f"{XGB}/predict", json=XGB_OK)
    assert r.status_code == 200 and "Predicted Biological Age of Patient" in r.json()
    assert client.post(f"{XGB}/predict", json={**XGB_OK, "mcv": 9000}).status_code == 422
    assert client.post(f"{XGB}/predict", json={**XGB_OK, "lncrp": -2.5}).status_code == 200


def test_bioage_v2_ok_and_bounds(client):
    r = client.post(f"{V2}/predict", json=V2_OK)
    assert r.status_code == 200 and "predicted_biological_age" in r.json()
    assert client.post(f"{V2}/predict", json={**V2_OK, "chronic_age": 10}).status_code == 422
    assert client.post(f"{V2}/predict", json={**V2_OK, "chronic_age": 95}).status_code == 422
    assert client.post(f"{V2}/predict", json={**V2_OK, "glucose_mmoll": 500}).status_code == 422


def test_gateway_health_all_up(client):
    r = client.get(f"{GATEWAY}/api/health")
    assert r.status_code == 200 and r.json()["all_up"] is True
