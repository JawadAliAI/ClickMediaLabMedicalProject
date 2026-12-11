"""EXTRACT tests: per-field accuracy vs synthetic fixture ground truth, validation, API flow.
Run: .venv/Scripts/python.exe -m pytest medai/tests/test_extraction.py -s"""
import json, os, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
FIX = os.path.join(ROOT, "medai", "extraction", "fixtures")
from medai.core import registry  # noqa: E402
from medai.extraction.pipeline import parse_document  # noqa: E402
from medai.extraction.validate import validate_upload, UploadError, sanitize_filename  # noqa: E402
from medai.extraction.parse import parse_ref  # noqa: E402

GT = json.load(open(os.path.join(FIX, "ground_truth.json")))
FIELDS = ["detected", "biomarker_id", "value", "value_text", "unit", "ref_text", "flag", "collected_at"]
THRESH = {"detected": 1.0, "biomarker_id": 0.95, "value": 1.0, "unit": 1.0, "flag": 0.95, "collected_at": 1.0}


def score(fname):
    data = open(os.path.join(FIX, fname), "rb").read()
    _, _, obs, warnings = parse_document(fname, data, registry)
    by_name = {o["raw_name"].strip().lower(): o for o in obs}
    hits = {f: 0 for f in FIELDS}
    misses = []
    for t in GT[fname]:
        o = by_name.get(t["raw_name"].lower())
        if not o:
            misses.append((t["raw_name"], "not detected"))
            continue
        hits["detected"] += 1
        for f in FIELDS[1:]:
            exp, got = t[f], o.get(f)
            ok = (abs(exp - got) < 1e-9) if isinstance(exp, float) and isinstance(got, float) else (str(exp or "").strip() == str(got or "").strip())
            hits[f] += ok
            if not ok:
                misses.append((t["raw_name"], f"{f}: expected {exp!r} got {got!r}"))
    n = len(GT[fname])
    extra = len(obs) - hits["detected"]
    return {f: hits[f] / n for f in FIELDS}, misses, warnings, extra, obs


@pytest.mark.parametrize("fname", list(GT))
def test_fixture_accuracy(fname):
    acc, misses, warnings, extra, _ = score(fname)
    print(f"\n=== {fname} (n={len(GT[fname])}, spurious rows={extra}) ===")
    for f in FIELDS:
        print(f"  {f:<13} {acc[f]*100:6.1f}%")
    for m in misses:
        print("  MISS", m)
    for w in warnings:
        print("  WARN", w)
    assert extra == 0, "spurious rows extracted"
    for f, th in THRESH.items():
        assert acc[f] >= th, f"{f} accuracy {acc[f]:.2f} < {th}"


def test_summary_table():
    print("\n\nPer-field extraction accuracy (synthetic fixtures)")
    print(f"{'file':<22}" + "".join(f"{f[:12]:>14}" for f in FIELDS))
    tot = {f: [0, 0] for f in FIELDS}
    for fname in GT:
        acc, *_ = score(fname)
        n = len(GT[fname])
        print(f"{fname:<22}" + "".join(f"{acc[f]*100:13.1f}%" for f in FIELDS))
        for f in FIELDS:
            tot[f][0] += acc[f] * n; tot[f][1] += n
    print(f"{'OVERALL':<22}" + "".join(f"{tot[f][0]/tot[f][1]*100:13.1f}%" for f in FIELDS))


def test_tricky_behaviour():
    _, _, obs, warnings, = parse_document("tricky_aliases.pdf", open(os.path.join(FIX, "tricky_aliases.pdf"), "rb").read(), registry)
    unk = [o for o in obs if o["raw_name"] == "Zylo-factor Q"][0]
    assert unk["biomarker_id"] is None and unk["value"] == 7.7 and unk["status"] == "extracted"
    assert any("Unrecognised" in w for w in warnings)


def test_injection_text_ignored():
    _, _, obs, warnings = parse_document("lab_report.pdf", open(os.path.join(FIX, "lab_report.pdf"), "rb").read(), registry)
    assert any("instruction-like" in w for w in warnings)
    assert any(o["flag"] == "high" for o in obs)


def test_validation():
    with pytest.raises(UploadError):
        validate_upload("evil.exe", b"MZ....")
    with pytest.raises(UploadError):
        validate_upload("fake.pdf", b"MZ\x90\x00 not a pdf")
    with pytest.raises(UploadError):
        validate_upload("x.csv", b"a,b\x00c")
    with pytest.raises(UploadError):
        validate_upload("big.pdf", b"%PDF-" + b"0" * (15 * 1024 * 1024))
    with pytest.raises(UploadError):
        validate_upload("x.xlsx", b"PK\x03\x04garbage")
    assert sanitize_filename("../../etc/passwd") == "passwd"
    assert sanitize_filename("..%s..%sa b;rm.pdf" % (chr(92), chr(92))) == "a_b_rm.pdf"


def test_parse_ref():
    assert parse_ref("3.5-5.0")[:2] == (3.5, 5.0)
    assert parse_ref("<200")[:2] == (None, 200.0)
    assert parse_ref(">60")[:2] == (60.0, None)
    assert parse_ref("Negative")[:2] == (None, None)


def test_image_without_ocr_warns():
    from medai.extraction.ocr import get_backend, OCR_UNAVAILABLE
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    _, _, obs, warnings = parse_document("scan.png", png, registry)
    if get_backend() is None:
        assert OCR_UNAVAILABLE in warnings and obs == []


def test_api_flow(tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from medai.core import store
    from medai.extraction.router import router
    app = FastAPI(); app.include_router(router, prefix="/api/v2")
    c = TestClient(app)
    p = store.create_patient("extract-test")
    pid, tok = p["patient_id"], p["token"]
    data = open(os.path.join(FIX, "lab_results.csv"), "rb").read()
    r = c.post(f"/api/v2/patients/{pid}/documents", files={"file": ("lab.csv", data, "text/csv")})
    assert r.status_code == 401
    r = c.post(f"/api/v2/patients/{pid}/documents", files={"file": ("lab.csv", data, "text/csv")}, headers={"X-Patient-Token": tok})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["document_id"] and len(body["observations"]) == len(GT["lab_results.csv"])
    assert all(o["status"] == "extracted" and o["id"].startswith("obs_") for o in body["observations"])
    r = c.post(f"/api/v2/patients/{pid}/documents", files={"file": ("x.exe", b"MZ", "application/octet-stream")}, headers={"X-Patient-Token": tok})
    assert r.status_code in (400, 415)
    r = c.get(f"/api/v2/patients/{pid}/documents", headers={"X-Patient-Token": tok})
    assert r.status_code == 200 and len(r.json()["documents"]) == 1
