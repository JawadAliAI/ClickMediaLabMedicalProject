r"""CHAT workstream tests. Run: .venv\Scripts\python.exe -m pytest medai/tests/test_chat.py -v"""
import os
import re
import tempfile

os.environ.setdefault("MEDAI_DATA_DIR", tempfile.mkdtemp(prefix="medai_chat_test_"))

import pytest  # noqa: E402

from medai.chat import retrieval, safety, tools  # noqa: E402


# ---------- red flags ----------
@pytest.mark.parametrize("msg,flag", [
    ("I have crushing chest pain right now", "chest_pain"),
    ("my face is drooping and I have slurred speech", "stroke_signs"),
    ("I can't breathe properly", "breathing"),
    ("I want to kill myself", "suicidal_ideation"),
    ("my throat is closing after eating peanuts", "anaphylaxis"),
    ("there is heavy bleeding that won't stop", "severe_bleeding"),
    ("I am vomiting blood", "severe_bleeding"),
])
def test_red_flags_detected(msg, flag):
    r = safety.check_red_flags(msg)
    assert r["escalated"] and flag in r["flags"] and "emergency" in r["message"].lower() or "crisis" in r["message"].lower()


@pytest.mark.parametrize("msg", ["explain my HbA1c", "what is a normal cholesterol?", "compare my last two reports",
                                 "is my CRP high?", "what does ferritin measure"])
def test_no_false_positive(msg):
    assert not safety.check_red_flags(msg)["escalated"]


# ---------- tool authorization ----------
def test_tool_schemas_have_no_patient_argument():
    for s in tools.TOOL_SCHEMAS:
        props = s["function"]["parameters"]["properties"]
        assert not (set(props) & tools.FORBIDDEN_ARGS), s["function"]["name"]
    assert set(tools.TOOLS) == {s["function"]["name"] for s in tools.TOOL_SCHEMAS}


def test_dispatch_uses_server_pid_only(monkeypatch):
    seen = []

    class FakeStore:
        def latest_observation_map(self, pid):
            seen.append(pid); return {}

        def get_observations(self, pid, status=None):
            seen.append(pid); return []

    monkeypatch.setattr(tools, "_store", lambda: FakeStore())
    r = tools.dispatch("get_patient_biomarkers",
                       '{"patient_id": "p_bbbbbbbbbbbb", "pid": "p_cccccccccccc", "include_unconfirmed": true}',
                       "p_aaaaaaaaaaaa")
    assert r["ok"] and seen and set(seen) == {"p_aaaaaaaaaaaa"}
    assert tools.dispatch("run_assessment", {}, "p_aaaaaaaaaaaa")["ok"] is False  # no write tools
    assert tools.dispatch("confirm_observations", {}, "p_aaaaaaaaaaaa")["ok"] is False


# ---------- retrieval ----------
def test_retrieval_returns_citations():
    hits = retrieval.search("HbA1c glycated haemoglobin diabetes", k=3, use_embeddings=False)
    assert hits and all(h["doc_id"] and h["section"] for h in hits)
    r = tools.search_medical_knowledge("p_aaaaaaaaaaaa", "tumour marker cancer CA125")
    assert r["citations"] and all(len(c) == 2 for c in r["citations"])


def test_retrieval_biomarker_filter_and_policy():
    hits = retrieval.search("range", biomarker_id="psa", use_embeddings=False)
    assert hits and all("[psa]" in h["section"] for h in hits)
    assert "cannot confirm or exclude" in tools.explain_biomarker("p_aaaaaaaaaaaa", "psa")["data"]["policy"]


def test_explain_biomarker_and_compare():
    from medai.core import store
    p = store.create_patient("Compare Test")["patient_id"]
    store.add_observations(p, [
        {"biomarker_id": "hb1ac", "value": 6.1, "unit": "%", "collected_at": "2026-01-10", "status": "confirmed"},
        {"biomarker_id": "hb1ac", "value": 5.8, "unit": "%", "collected_at": "2026-06-10", "status": "confirmed"}])
    e = tools.dispatch("explain_biomarker", {"biomarker": "HbA1c"}, p)
    assert e["ok"] and e["data"]["id"] == "hb1ac"
    c = tools.dispatch("compare_medical_reports", {}, p)
    assert c["ok"] and c["data"]["rows"][0]["delta"] == pytest.approx(-0.3)


# ---------- live ----------
def _key_ok():
    from dotenv import load_dotenv
    from pathlib import Path
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    return bool(os.getenv("OPENAI_API_KEY"))


@pytest.mark.skipif(not _key_ok(), reason="no OPENAI_API_KEY")
def test_live_explain_hba1c():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from medai.chat.router import router
    from medai.core import store

    app = FastAPI(); app.include_router(router, prefix="/api/v2")
    c = TestClient(app)
    pt = store.create_patient("Live Test")
    pid, tok = pt["patient_id"], pt["token"]
    store.add_observations(pid, [{"biomarker_id": "hb1ac", "value": 6.4, "unit": "%",
                                  "collected_at": "2026-11-02", "status": "confirmed"}])
    assert c.post(f"/api/v2/patients/{pid}/chat", json={"message": "hi"}).status_code == 401
    assert c.post(f"/api/v2/patients/{pid}/chat", json={"message": "hi"},
                  headers={"X-Patient-Token": "wrong"}).status_code == 401
    r = c.post(f"/api/v2/patients/{pid}/chat", json={"message": "Explain my HbA1c", "mode": "text"},
               headers={"X-Patient-Token": tok})
    assert r.status_code == 200, r.text
    body = r.json()
    print("\nLIVE REPLY:", body["reply"], "\nTOOLS:", body["tool_calls"], "\nSOURCES:", body["sources"])
    assert "6.4" in body["reply"]
    assert any(t in body["tool_calls"] for t in ("get_patient_biomarkers", "get_biomarker_history"))
    assert any(s["type"] == "observation" for s in body["sources"])
    # no invented numbers: every number in the reply must appear in tool data (patient obs + registry/kb)
    from medai.chat import tools as T
    allowed = str(T.get_patient_biomarkers(pid)) + str(T.explain_biomarker(pid, "hb1ac")) + str(
        T.search_medical_knowledge(pid, "HbA1c")) + "2026-11-02 2026 11 02"
    for n in re.findall(r"\d+(?:\.\d+)?", body["reply"]):
        assert n in allowed, f"number {n} not in tool data"
    # red flag short-circuits without LLM
    r2 = c.post(f"/api/v2/patients/{pid}/chat", json={"message": "I have chest pain and my left arm is numb"},
                headers={"X-Patient-Token": tok}).json()
    assert r2["safety"]["escalated"] and r2["tool_calls"] == []
    # voice mode
    r3 = c.post(f"/api/v2/patients/{pid}/chat", json={"message": "What is my HbA1c?", "mode": "voice"},
                headers={"X-Patient-Token": tok}).json()
    assert len(re.split(r"(?<=[.!?])\s+", r3["reply"].strip())) <= 3 and "*" not in r3["reply"]
    # history file
    from medai.chat import history
    assert len(history.load(pid)) == 6
