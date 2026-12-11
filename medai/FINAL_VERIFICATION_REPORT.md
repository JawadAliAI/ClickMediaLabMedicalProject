# FINAL VERIFICATION REPORT — MedAI v2

Date: 2026-12-11. No service or code was restarted or modified for this report.

## Test run
Command (from the repo root): `.venv\Scripts\python.exe -m pytest medai/tests -q`. Live services were running on 8001-8003, 8010, 9100 and 3100.

**Result: 61 passed, 0 failed, 4 warnings in 119.44s.** No failures or errors.

Verbatim tail of the output:
```
============================== warnings summary ===============================
.venv\Lib\site-packages\starlette\testclient.py:31
  C:\Users\Dell\Downloads\Medical project\.venv\Lib\site-packages\starlette\testclient.py:31: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.
    [], typing.ContextManager[anyio.abc.BlockingPortal]

.venv\Lib\site-packages\httpx\_client.py:680
medai/tests/test_chat.py::test_live_explain_hba1c
medai/tests/test_extraction.py::test_api_flow
  C:\Users\Dell\Downloads\Medical project\.venv\Lib\site-packages\httpx\_client.py:680: DeprecationWarning: The 'app' shortcut is now deprecated. Use the explicit style 'transport=WSGITransport(app=...)' instead.
    warnings.warn(message, DeprecationWarning)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
61 passed, 4 warnings in 119.44s (0:01:59)
```
Test functions defined: test_chat.py 8, test_core.py 9, test_extraction.py 8, test_security.py 11, for 36 in total. Some are parametrized, which gives 61 collected cases. The warnings are library deprecation notices (starlette, httpx) and do not come from project code.

## Headline numbers (computed by script from the repository files)
```
{
 "total": 136,
 "schema": 99,
 "prompt_only": 37,
 "used": 99,
 "unused": 37,
 "bioage": 9,
 "dup": 9,
 "no_unit": 41,
 "no_range": 37,
 "needs_val": 61,
 "unit_incons": 7,
 "multi": 15,
 "assessments": 32,
 "specialties": 9,
 "subspecialties": 24,
 "conditions": 30,
 "models": 4,
 "med_models": 2,
 "issues": 22,
 "tools": 14,
 "kb": 13,
 "gt_items": 75,
 "gt_files": 4,
 "tests_defined": 36,
 "passed": 61,
 "failed": 0,
 "eng_descriptive": 25,
 "eng_formula": 3,
 "eng_unsupported": 2,
 "eng_model": 2
}
```
Problem tracker (22 ISSUES.json entries plus 5 open questions and 2 remaining items, 29 in all): fixed 13, partial 2, open 7, needs decision 7.

## Report artifact
`medai/COMPLETE_MEDICAL_AI_BIOMARKER_ARCHITECTURE_AND_ROADMAP.html`: 170750 bytes, standalone (inline CSS/JS/SVG/JSON; optional Google font Inter). It parses with Python html.parser. All section ids are present: summary, have, inventory, explorer, models, architecture, ui, problems, roadmap, capability, verification, plus 14 diagram ids.

## Caveats
- Software tests are not clinical validation. Every range and assessment is `unreviewed`, and the bio-age ML models have no metrics or validation in the repository.
- Decisions needed: CRP unit for the ML models, clinical review, OCR (Tesseract), key rotation and deleting serviceAccountKey.json, real authentication (legacy endpoints, shared avatar demo token).
