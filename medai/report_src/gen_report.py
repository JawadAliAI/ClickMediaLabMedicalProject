import json, csv, os, re, html, sys
from collections import Counter
ROOT = r"c:\Users\Dell\Downloads\Medical project"
M = os.path.join(ROOT, "medai")
P = lambda *a: os.path.join(M, *a)
E = html.escape
reg = json.load(open(P("registry", "BIOMARKER_REGISTRY.json"), encoding="utf-8"))
bms_all = reg["biomarkers"]
bms = [b for b in bms_all if not b["flags"].get("covariate")]
models = json.load(open(P("models", "MODEL_REGISTRY.json"), encoding="utf-8"))
issues = json.load(open(P("audit", "ISSUES.json"), encoding="utf-8"))
acfg = json.load(open(P("config", "assessments.json"), encoding="utf-8"))
A = acfg["assessments"]
cls = json.load(open(P("config", "classification.json"), encoding="utf-8"))
gt = json.load(open(P("extraction", "fixtures", "ground_truth.json"), encoding="utf-8"))
csvrows = {f: sum(1 for _ in csv.DictReader(open(P("registry", f), encoding="utf-8"))) for f in
           ["COMPLETE_BIOMARKER_INVENTORY.csv", "BIOMARKER_MODEL_MAPPING.csv", "BIOMARKER_DEPARTMENT_MAPPING.csv", "BIOMARKER_DISEASE_MAPPING.csv"]}
kb = sorted(os.listdir(P("chat", "knowledge")))
kb = [k for k in kb if k.endswith(".md")]
toolsrc = open(P("chat", "tools.py"), encoding="utf-8").read()
tool_names = re.findall(r"^def ([a-z][a-z_]+)\(pid", toolsrc, re.M)
tests_src = {f: re.findall(r"^def (test_\w+)", open(P("tests", f), encoding="utf-8").read(), re.M) for f in os.listdir(P("tests")) if f.startswith("test_")}
pyt = open(sys.argv[1], encoding="utf-8").read()
m = re.search(r"(\d+) passed(?:, (\d+) failed)?.*? in ([\d.]+)s", pyt)
passed = int(m.group(1)); failed = int(m.group(2) or 0); dur = m.group(3)
errors = re.findall(r"^(FAILED|ERROR) .*$", pyt, re.M)
sec_fixes = open(P("security", "SECURITY_FIXES.md"), encoding="utf-8").read()

# ---- counts ----
total = len(bms)
fl = lambda k: sum(1 for b in bms if b["flags"].get(k))
used = sum(1 for b in bms if b.get("models"))
bioage_used = sum(1 for b in bms if any(x in ("bioage_xgb", "bioage_v2") for x in b.get("models", [])))
dup = sum(1 for b in bms if len([s for s in b.get("models", [])]) >= 3)
multi = sum(1 for b in bms if len(b.get("specialties", [])) > 1)
spec_c = Counter(s for b in bms for s in b.get("specialties", []))
model_c = Counter(x for b in bms for x in b.get("models", []))
C = dict(total=total, schema=total - fl("prompt_only"), prompt_only=fl("prompt_only"), used=used, unused=total - used,
         bioage=bioage_used, dup=dup, no_unit=fl("no_unit_in_repo"), no_range=fl("no_range_in_repo"),
         needs_val=fl("needs_medical_validation"), unit_incons=fl("unit_inconsistency"), multi=multi,
         assessments=len(A), specialties=len(cls["specialties"]),
         subspecialties=sum(len(s["subspecialties"]) for s in cls["specialties"]),
         conditions=sum(len(ss["conditions"]) for s in cls["specialties"] for ss in s["subspecialties"]),
         models=len(models), med_models=sum(1 for x in models if x["type"] == "ml_regressor"),
         issues=len(issues), tools=len(tool_names), kb=len(kb), gt_items=sum(len(v) for v in gt.values()), gt_files=len(gt),
         tests_defined=sum(len(v) for v in tests_src.values()), passed=passed, failed=failed)
eng = Counter(a["engine"]["type"] for a in A)
sev = Counter(i["severity"] for i in issues)
for k, v in eng.items(): C["eng_" + k] = v
json.dump(C, open(os.path.join(os.path.dirname(sys.argv[1]), "counts.json"), "w"), indent=1)

FIXED = {"ISS-002", "ISS-004", "ISS-005", "ISS-007", "ISS-008", "ISS-011", "ISS-012", "ISS-013", "ISS-015", "ISS-016"}
V2 = {"ISS-010": ("fixed (v2)", "medai/tests/* — %d test functions; this run: %d passed" % (C["tests_defined"], passed)),
      "ISS-014": ("fixed (v2 path)", "medai/core/store.py persists observations+assessment snapshots; medai/chat/tools.py get_patient_biomarkers / get_prediction_result"),
      "ISS-022": ("fixed (v2)", "medai/extraction/* upload + PDF/CSV/XLSX parse + confirm step; test_extraction.py; OCR for images needs Tesseract"),
      "ISS-006": ("partial", "DocAva customAPI.mjs:200-221 calls /api/v2/patients/{pid}/chat (mode=voice) but with ONE shared demo patient/token from .env; legacy direct-OpenAI fallback remains"),
      "ISS-001": ("partial", "v2 endpoints require X-Patient-Token (medai/core/auth.py, test_auth_isolation_http); legacy ProWellChatDoc endpoints still unauthenticated (SECURITY_FIXES.md 'Not fixed')"),
      "ISS-003": ("needs decision", "SECURITY_FIXES.md: serviceAccountKey.json still on disk; revoke in GCP then delete; rotate OPENAI/GEMINI keys"),
      "ISS-017": ("needs decision", "SECURITY_FIXES.md: retention/encryption/deletion policy needed"),
      }
def status(i):
    if i["id"] in FIXED: return "fixed", "medai/security/SECURITY_FIXES.md row " + i["id"]
    if i["id"] in V2: return V2[i["id"]]
    return "open", "No change recorded in SECURITY_FIXES.md or v2 code"
probs = []
for i in issues:
    s, ev = status(i)
    probs.append(dict(id=i["id"], sev=i["severity"], file=i["file"] + (":" + i["line"] if i["line"] not in ("-", "") else ""),
                      problem=i["root_cause"], evidence=i["evidence"], status=s, status_ev=ev, solution=i["proposed_solution"], accept=i["acceptance_criteria"]))
extra = [
    ("OQ-1", "high", "medai/core/OPEN_QUESTIONS.md Q1", "CRP unit convention for bio-age ML models unresolved", "XGB lncrp splits all in [0.01,1.54]; v2 scaler CRP mean 4.52 / SD 4.33 (MODEL_AUDIT.md §3-4)", "needs decision", "Obtain training data/script or author confirmation; set model_transforms divide_by in build_config.py", "Documented unit, sensitivity re-run, warning removed only after evidence"),
    ("OQ-2", "medium", "medai/core/OPEN_QUESTIONS.md Q2", "PhenoAge age eligibility 20-85 is a conservative choice", "NHANES III derivation adults >=20", "needs decision", "Clinical review of age bounds", "Signed-off eligibility rule in assessments.json"),
    ("OQ-3", "high", "medai/core/OPEN_QUESTIONS.md Q3", "Reference ranges unreviewed; many markers lack unit/range", "%d without unit, %d without range in registry" % (C["no_unit"], C["no_range"]), "needs decision", "Clinician/lab review of every range; add units", "clinical_review_status=reviewed per biomarker"),
    ("OQ-4", "medium", "medai/core/OPEN_QUESTIONS.md Q4", "Plausibility bounds intentionally wide, not clinical", "build_config.py PLAUS", "needs decision", "Clinical review", "Reviewed bounds table"),
    ("OQ-5", "medium", "medai/core/OPEN_QUESTIONS.md Q5", "FIB-4 / ASCVD not offered", "Platelets lack unit; BP & smoking not captured", "open", "Capture BP, smoking, platelet unit; implement validated scores deterministically", "Scores reproduce published worked examples in tests"),
    ("REM-1", "medium", "medai/extraction/ocr.py", "Image / scanned-PDF OCR requires local Tesseract", "ocr.py OCR_UNAVAILABLE message; test_image_without_ocr_warns", "needs decision", "Install Tesseract + pytesseract or approve a cloud OCR backend", "Scanned fixture extracts with ground-truth accuracy"),
    ("REM-2", "medium", "medai/security/SECURITY_FIXES.md", "Backends bind 0.0.0.0; red-flag detector English-only keyword matching", "SECURITY_FIXES.md 'Not fixed'", "open", "Bind 127.0.0.1; clinically reviewed multilingual eval set", "Port scan from LAN fails; red-flag eval recall reported"),
]
for e in extra:
    probs.append(dict(id=e[0], sev=e[1], file=e[2], problem=e[3], evidence=e[4], status=e[5], status_ev=e[2], solution=e[6], accept=e[7]))
st_c = Counter(p["status"].split(" ")[0] for p in probs)

# ---- data for page ----
bm_slim = [dict(id=b["id"], n=b["name"], u=b["units"].get("canonical"), sp=b.get("specialties", []), m=b.get("models", []),
                po=b["flags"].get("prompt_only"), nv=b["flags"].get("needs_medical_validation"), ui=b["flags"].get("unit_inconsistency"),
                nu=b["flags"].get("no_unit_in_repo"), nr=b["flags"].get("no_range_in_repo")) for b in bms]
a_slim = {a["id"]: dict(n=a["name"], d=a["description"], r=a["required"], o=a["optional"], alt=a.get("alternatives", []),
                        e=a["engine"], ot=a["output_type"], el=a["eligibility"], lim=a["limitations"], ev=a.get("evidence", []),
                        cr=a["clinical_review_status"]) for a in A}
bmname = {b["id"]: b["name"] for b in bms_all}
DATA = dict(cls=cls, a=a_slim, bm=bm_slim, names=bmname)

# ---- SVG helpers ----
def svg(w, h, nodes, edges, title):
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{E(title)}" class="dg"><defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="#5b6b7f"/></marker></defs>']
    pos = {}
    for n in nodes:
        k, x, y, wd, label = n[:5]; cl = n[5] if len(n) > 5 else "b"
        lines = label.split("|"); hh = 18 + 15 * len(lines)
        pos[k] = (x, y, wd, hh)
        out.append(f'<g class="n {cl}"><rect x="{x}" y="{y}" width="{wd}" height="{hh}" rx="8"/>')
        for j, l in enumerate(lines):
            out.append(f'<text x="{x+wd/2}" y="{y+22+15*j}" text-anchor="middle"{" class=\"t1\"" if j==0 else ""}>{E(l)}</text>')
        out.append("</g>")
    for e in edges:
        a, b = e[0], e[1]; lab = e[2] if len(e) > 2 else ""
        ax, ay, aw, ah = pos[a]; bx, by, bw, bh = pos[b]
        acx, acy, bcx, bcy = ax + aw/2, ay + ah/2, bx + bw/2, by + bh/2
        if abs(acy - bcy) > max(ah, bh) / 2 + 4 and abs(acx - bcx) < (aw + bw) / 2:
            x1, y1 = acx, (ay + ah if bcy > acy else ay); x2, y2 = bcx, (by if bcy > acy else by + bh)
        else:
            x1, y1 = (ax + aw if bcx > acx else ax), acy; x2, y2 = (bx if bcx > acx else bx + bw), bcy
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" marker-end="url(#ar)"/>')
        if lab: out.append(f'<text class="el" x="{(x1+x2)/2}" y="{(y1+y2)/2-4}" text-anchor="middle">{E(lab)}</text>')
    out.append("</svg>")
    return "".join(out)

D = {}
D["current"] = ("Current architecture (before v2, per PLATFORM_AUDIT.md §1)", svg(980, 330, [
    ("ui", 20, 140, 170, "Browser|combined/static/index.html", "u"),
    ("gw", 240, 140, 150, "Gateway :9100|thin proxy, no auth"),
    ("chat", 450, 10, 220, "ProWellChatDoc :8010|gpt-4o-mini, data/*.json"),
    ("ins", 450, 80, 220, "Insight API :8001|LLM report, defaults=normal", "w"),
    ("x", 450, 150, 220, "Bio-age XGB :8002|xgb_model_reg.pkl"),
    ("v2", 450, 220, 220, "Bio-age v2 :8003|LinearRegression+scaler"),
    ("ava", 240, 260, 150, "DocAva UI :5173|iframe"),
    ("avb", 450, 280, 220, "DocAva backend :3100|direct OpenAI, no context", "w"),
    ("oa", 760, 100, 190, "OpenAI API|PHI egress", "x"),
], [("ui", "gw"), ("gw", "chat"), ("gw", "ins"), ("gw", "x"), ("gw", "v2"), ("ui", "ava"), ("ava", "avb"), ("chat", "oa"), ("ins", "oa"), ("avb", "oa")], "current"))
D["v2"] = ("Implemented v2 architecture (medai/api.py mounted in combined/gateway.py)", svg(980, 400, [
    ("ui", 20, 30, 190, "assess.html workspace|implemented", "u"),
    ("ava", 20, 300, 190, "DocAva avatar|mode=voice (demo pid)", "u"),
    ("gw", 250, 160, 160, "Gateway :9100|/api/v2 router"),
    ("auth", 450, 10, 200, "core/auth.py|X-Patient-Token", "g"),
    ("ext", 450, 80, 200, "extraction/*|upload→parse→validate"),
    ("core", 450, 160, 200, "core/eligibility + routing|registry, formulas"),
    ("chat", 450, 250, 200, "chat/router.py|tools + safety + RAG"),
    ("store", 720, 160, 220, "core/store.py → medai/data/|patients, obs, docs, snapshots", "g"),
    ("ml", 720, 40, 220, "bioage_xgb :8002 / v2 :8003|via model_transforms"),
    ("oa", 720, 290, 220, "OpenAI (explanation only)|chat + embeddings", "x"),
], [("ui", "gw"), ("ava", "gw"), ("gw", "auth"), ("gw", "ext"), ("gw", "core"), ("gw", "chat"), ("ext", "store"), ("core", "store"), ("core", "ml"), ("chat", "store"), ("chat", "oa")], "v2"))
sp = cls["specialties"]
tn = [("root", 400, 10, 180, "Classification|%d specialties" % len(sp), "g")]
te = []
for i, s in enumerate(sp):
    nsub = len(s["subspecialties"]); nas = sum(len(c["assessments"]) for ss in s["subspecialties"] for c in ss["conditions"])
    x = 10 + (i % 4) * 245; y = 110 + (i // 4) * 80
    tn.append(("s%d" % i, x, y, 225, "%s|%d subspecialties · %d assessments" % (s["name"], nsub, nas)))
    if i < 4: te.append(("root", "s%d" % i))
D["tree"] = ("Classification tree (medai/config/classification.json)", svg(1000, 110 + 80 * ((len(sp) + 3) // 4) + 10, tn, te, "tree"))
D["rel"] = ("Biomarker relationships (registry → assessments → engines)", svg(980, 300, [
    ("bm", 20, 120, 200, "%d biomarkers|BIOMARKER_REGISTRY.json" % total, "g"),
    ("al", 20, 30, 200, "aliases / abbreviations|resolve_alias()"),
    ("un", 20, 220, 200, "units + conversions|convert() → canonical"),
    ("dp", 290, 40, 200, "%d specialties (many-to-many)|%d rows dept CSV" % (len(spec_c), csvrows["BIOMARKER_DEPARTMENT_MAPPING.csv"])),
    ("as", 290, 140, 200, "%d assessments|required / optional / alternatives" % len(A)),
    ("ds", 290, 230, 200, "disease mapping|%d rows (general assoc.)" % csvrows["BIOMARKER_DISEASE_MAPPING.csv"]),
    ("en", 560, 140, 180, "engine|model / formula / descriptive"),
    ("out", 790, 140, 170, "output|bio-age, score, panel"),
], [("al", "bm"), ("un", "bm"), ("bm", "dp"), ("bm", "as"), ("bm", "ds"), ("as", "en"), ("en", "out")], "rel"))
D["er"] = ("Data model / ER (CONTRACT.md core data shapes; medai/core/store.py)", svg(980, 320, [
    ("p", 20, 120, 210, "Patient|patient_id p_<12hex>, token|display_name, age, sex, height, weight", "g"),
    ("o", 330, 10, 250, "Observation|biomarker_id, value, unit, canonical|ref_low/high, flag, status, supersedes"),
    ("d", 330, 130, 250, "Document|document_id, filename, meta|→ observations (source.document_id)"),
    ("a", 330, 230, 250, "Assessment snapshot|assessment_id, engine, inputs_snapshot|result, model_version, warnings"),
    ("c", 680, 230, 270, "Chat history|message, reply, sources, tool_calls|safety{escalated}"),
    ("r", 680, 10, 270, "Registry biomarker (config)|id, aliases, units, reference_ranges"),
    ("ac", 680, 120, 270, "Assessment profile (config)|required, optional, engine, limitations"),
], [("p", "o", "1:N"), ("p", "d", "1:N"), ("p", "a", "1:N"), ("d", "o", "1:N"), ("o", "r", "N:1"), ("a", "ac", "N:1"), ("p", "c", "1:N")], "er"))
D["extract"] = ("Report extraction flow (medai/extraction/pipeline.py)", svg(980, 200, [
    ("u", 10, 70, 140, "Upload|PDF/PNG/JPG/CSV/XLSX", "u"), ("t", 180, 70, 150, "Text/table read|parse.py; OCR=Tesseract"),
    ("x", 360, 70, 150, "Extract rows|extract.py, alias resolve"), ("v", 540, 70, 150, "Validate|units, plausibility"),
    ("s", 720, 20, 120, "status=extracted|stored", "g"), ("h", 720, 120, 120, "Human review|confirm/correct", "u"),
    ("c", 870, 70, 100, "confirmed|obs", "g")], [("u", "t"), ("t", "x"), ("x", "v"), ("v", "s"), ("s", "h"), ("h", "c")], "extract"))
D["elig"] = ("Eligibility flow (medai/core/eligibility.py check())", svg(980, 200, [
    ("a", 10, 70, 150, "Assessment id|config profile"), ("m", 190, 70, 170, "latest_observation_map|confirmed only", "g"),
    ("r", 390, 70, 150, "Required + alternatives|present?"), ("v", 570, 70, 150, "Units / plausibility|valid?"),
    ("ok", 760, 10, 200, "can_run = true|available", "g"), ("no", 760, 120, 200, "can_run = false|missing_required / invalid", "w")],
    [("a", "m"), ("m", "r"), ("r", "v"), ("v", "ok", "yes"), ("v", "no", "no")], "elig"))
D["route"] = ("Model routing flow (medai/core/routing.py run())", svg(980, 260, [
    ("e", 10, 110, 150, "Eligible?|check()"), ("t", 200, 110, 150, "engine.type"),
    ("m", 410, 10, 230, "model → bioage_xgb / bioage_v2|model_transforms (CRP ÷10)"), ("f", 410, 80, 230, "formula → PhenoAge / eGFR / HOMA-IR|formulas.py + citation"),
    ("d", 410, 150, 230, "descriptive → lab panel|value vs reference range"), ("u", 410, 215, 230, "unsupported → explicit reason", "w"),
    ("s", 720, 110, 230, "save_assessment snapshot|inputs, version, warnings", "g")],
    [("e", "t"), ("t", "m"), ("t", "f"), ("t", "d"), ("t", "u"), ("m", "s"), ("f", "s"), ("d", "s")], "route"))
D["bioage"] = ("Biological age flow", svg(980, 210, [
    ("i", 10, 80, 170, "9 PhenoAge labs + age|confirmed obs", "g"), ("c", 210, 80, 160, "convert to SI|g/L, µmol/L, mmol/L"),
    ("g", 400, 80, 150, "age 20–85 gate|all 9 required"), ("p", 590, 10, 200, "PhenoAge Levine 2018|closed form, ln CRP mg/dL"),
    ("x", 590, 80, 200, "bioage_xgb :8002|warning: CRP unverified", "w"), ("v", 590, 150, 200, "bioage_v2 :8003|warning: CRP unverified", "w"),
    ("o", 830, 80, 140, "Result + limitations|non-diagnostic")],
    [("i", "c"), ("c", "g"), ("g", "p"), ("g", "x"), ("g", "v"), ("p", "o"), ("x", "o"), ("v", "o")], "bioage"))
D["report"] = ("Report generation (assess.html result card)", svg(980, 160, [
    ("s", 10, 50, 170, "Assessment snapshot|stored", "g"), ("r", 220, 50, 180, "Result card|value, range, flag"),
    ("l", 440, 50, 180, "Limitations + warnings|from config & engine"), ("h", 660, 50, 140, "History list|per patient"),
    ("p", 840, 50, 130, "Print report|browser print", "u")], [("s", "r"), ("r", "l"), ("l", "h"), ("h", "p")], "report"))
D["chat"] = ("Chatbot + tools + RAG (medai/chat)", svg(980, 330, [
    ("u", 10, 140, 150, "User message|text / voice", "u"), ("sf", 190, 140, 160, "safety.py red flags|before LLM", "w"),
    ("esc", 190, 250, 160, "Fixed escalation text|no LLM call", "w"), ("llm", 390, 140, 180, "router.py LLM|tool_choice=auto, t=0.2"),
    ("t", 620, 20, 340, "%d tools (server-side pid only)|e.g. get_patient_biomarkers, explain_biomarker" % len(tool_names)),
    ("rag", 620, 120, 340, "retrieval.py: BM25 + embeddings|%d knowledge docs, citations" % len(kb)),
    ("st", 620, 220, 340, "store / registry / assessments|patient-scoped data", "g"),
    ("rep", 390, 260, 180, "reply + sources + tool_calls|+ safety{}")],
    [("u", "sf"), ("sf", "esc", "red flag"), ("sf", "llm", "ok"), ("llm", "t"), ("llm", "rag"), ("t", "st"), ("llm", "rep")], "chat"))
D["ctx"] = ("Patient context flow", svg(980, 160, [
    ("p", 10, 50, 150, "Profile|age, sex, ht, wt", "g"), ("o", 190, 50, 160, "Confirmed observations", "g"),
    ("a", 380, 50, 160, "Assessment snapshots", "g"), ("t", 570, 50, 180, "Chat tools read store|token-bound pid"),
    ("r", 790, 50, 170, "Grounded answer|cites obs / assessment")], [("p", "o"), ("o", "a"), ("a", "t"), ("t", "r")], "ctx"))
D["avatar"] = ("Avatar integration (DocAva customAPI.mjs:195-221)", svg(980, 200, [
    ("f", 10, 70, 160, "DocAva frontend :5173|mic / text", "u"), ("b", 200, 70, 170, "DocAva backend :3100|Whisper STT"),
    ("c", 400, 10, 240, "MedAI /api/v2/.../chat mode=voice|SHARED demo pid+token (.env)", "w"), ("o", 400, 130, 240, "Fallback: direct OpenAI|(legacy, no context)", "x"),
    ("p", 680, 70, 150, "Piper TTS + lip-sync|visemes"), ("v", 860, 70, 110, "Avatar speaks", "u")],
    [("f", "b"), ("b", "c"), ("b", "o", "on error"), ("c", "p"), ("o", "p"), ("p", "v")], "avatar"))
D["sec"] = ("Security architecture (implemented vs open)", svg(980, 280, [
    ("t", 10, 20, 230, "v2 token auth|constant-time, pid regex", "g"), ("pt", 10, 100, 230, "Legacy path-traversal fix|validate_user_id", "g"),
    ("cors", 10, 180, 230, "CORS restricted|localhost origins", "g"), ("rf", 270, 20, 230, "Red-flag detector|chat + v2 chat", "g"),
    ("inj", 270, 100, 230, "Prompt-injection delimiting|<patient_data>", "g"), ("err", 270, 180, 230, "Generic errors|no leakage", "g"),
    ("k", 560, 20, 400, "OPEN: rotate OpenAI/Gemini keys; delete serviceAccountKey.json", "x"),
    ("la", 560, 100, 400, "OPEN: legacy chat endpoints unauthenticated; real user auth", "x"),
    ("bd", 560, 180, 400, "OPEN: bind 127.0.0.1; retention/encryption; PHI logs (server.js)", "x")], [], "sec"))

# ---- render pieces ----
def bars(items, color="#2563eb", unit=""):
    mx = max(v for _, v in items) or 1; h = 26 * len(items) + 10
    o = [f'<svg viewBox="0 0 520 {h}" class="bar" role="img">']
    for i, (k, v) in enumerate(items):
        y = 5 + i * 26; w = 300 * v / mx
        o.append(f'<text x="190" y="{y+15}" text-anchor="end">{E(str(k))}</text><rect x="198" y="{y+2}" width="{w:.1f}" height="18" rx="3" fill="{color}"/><text x="{204+w:.1f}" y="{y+15}" class="v">{v}{unit}</text>')
    o.append("</svg>"); return "".join(o)

def tag(s):
    c = {"fixed": "ok", "partial": "warn", "open": "bad", "needs": "dec"}.get(s.split(" ")[0], "")
    return f'<span class="tag {c}">{E(s)}</span>'

prob_rows = "".join(f'<tr data-st="{E(p["status"].split(" ")[0])}"><td><b>{E(p["id"])}</b><br><span class="sev {p["sev"]}">{p["sev"]}</span></td><td>{tag(p["status"])}<div class="small">{E(p["status_ev"])}</div></td><td><code>{E(p["file"])}</code></td><td>{E(p["problem"])}<div class="small muted">{E(p["evidence"])}</div></td><td>{E(p["solution"])}</td><td>{E(p["accept"])}</td></tr>' for p in probs)

def mcard(x):
    ins = "".join(f'<li><code>{E(i["feature"])}</code> <span class="muted">{E(i["unit"])}</span></li>' for i in x.get("inputs", []) if isinstance(i, dict))
    arch = x.get("architecture"); arch = ", ".join(f"{k}={v}" for k, v in arch.items()) if isinstance(arch, dict) else str(arch)
    lim = "".join(f"<li>{E(str(l))}</li>" for l in x.get("limitations", []))
    return f'''<div class="card model"><h3>{E(x["name"])}</h3><div class="kv"><span>ID</span><code>{E(x["id"])}</code><span>Type</span>{E(x["type"])}<span>Framework</span>{E(str(x["framework"]))}<span>Artifact</span><code>{E(str(x["artifact_path"]))}</code><span>Target</span>{E(str(x["target"]))}<span>Architecture</span>{E(arch)}<span>Metrics</span><b class="bad-t">none in repository</b><span>Validation</span>{tag("open")} {E(str(x["validation_status"]))}</div>{"<h4>Inputs (in order)</h4><ol>"+ins+"</ol>" if ins else ""}<h4>Limitations</h4><ul>{lim}</ul></div>'''

ga = {a["id"]: a for a in A}
cap_rows = []
specname = {s["id"]: s["name"] for s in sp}
for a in A:
    req = a["required"]; opt = a["optional"]; alt = sorted({b for g in a.get("alternatives", []) for b in g})
    allb = set(req) | set(opt) | set(alt)
    avail = sum(1 for b in allb if b in bmname)
    unitless = [b for b in allb if any(x["id"] == b and (x["nu"] or x["nr"]) for x in bm_slim)]
    et = a["engine"]["type"]
    eng_s = {"model": "ML model (" + str(a["engine"]["ref"]) + ")", "formula": "formula (" + str(a["engine"]["ref"]) + ")", "descriptive": "descriptive panel", "unsupported": "unsupported"}[et]
    missing = a["limitations"][0] if et == "unsupported" else (("No unit/range in registry: " + ", ".join(unitless)) if unitless else "—")
    cap_rows.append(f'<tr class="{ "uns" if et=="unsupported" else ""}"><td>{E(specname.get(a["specialty"], a["specialty"]))}</td><td><b>{E(a["name"])}</b><br><code class="small">{E(a["id"])}</code></td><td>{len(req)}</td><td>{len(opt)}</td><td>{len(alt)}</td><td>{avail}/{len(allb)}</td><td>{tag("open" if et=="unsupported" else "fixed") if False else ""}{E(eng_s)}</td><td>{"no" if et=="unsupported" else "yes (result card + print)"}</td><td>{"explains why unsupported" if et=="unsupported" else "yes (generic tools)"}</td><td class="small">{E(missing)}</td><td>{tag("needs decision") if False else '<span class="tag dec">'+E(a["clinical_review_status"])+'</span>'}</td></tr>')

dsec = "".join(f'<figure class="dgw" id="dg-{k}"><figcaption>{E(t)}</figcaption>{s}</figure>' for k, (t, s) in D.items())
spec_bars = bars(sorted(spec_c.items(), key=lambda x: -x[1]))
flag_bars = bars([("Total unique", total), ("Used by ≥1 model", used), ("Not used by any model", total - used), ("Used by bio-age models", bioage_used), ("Duplicated across 3 services", dup), ("Missing unit", C["no_unit"]), ("Missing range", C["no_range"]), ("Needs medical validation", C["needs_val"]), ("Unit inconsistency flag", C["unit_incons"]), ("In >1 specialty", multi)], "#0f766e")
eng_bars = bars(sorted(eng.items(), key=lambda x: -x[1]), "#7c3aed")
sev_bars = bars([(k, sev[k]) for k in ("critical", "high", "medium", "low")], "#dc2626")
model_bars = bars(sorted(model_c.items(), key=lambda x: -x[1]), "#ea580c")

test_list = "".join(f"<li><code>{E(f)}</code> — {len(v)} test functions: {', '.join(E(t) for t in v)}</li>" for f, v in sorted(tests_src.items()))
fail_txt = "<pre>" + E("\n".join(errors)) + "</pre>" if errors else "<p>No failures or errors.</p>"
summary_line = re.search(r"^=+ .*passed.*=+$|^\d+ passed.*$", pyt, re.M).group(0)

TPL = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tpl.html"), encoding="utf-8").read()
rep = dict(C={k: str(v) for k, v in C.items()})
out = TPL
for k, v in C.items(): out = out.replace("{{" + k + "}}", str(v))
for k, v in dict(DATA=json.dumps(DATA, ensure_ascii=False).replace("</", "<\\/"), PROB_ROWS=prob_rows, MODELS="".join(mcard(x) for x in models),
                 CAP_ROWS="".join(cap_rows), DIAGRAMS=dsec, SPEC_BARS=spec_bars, FLAG_BARS=flag_bars, ENG_BARS=eng_bars, SEV_BARS=sev_bars,
                 MODEL_BARS=model_bars, TEST_LIST=test_list, FAILS=fail_txt, PYSUM=E(summary_line), DUR=dur,
                 ST_FIXED=str(st_c.get("fixed", 0)), ST_PARTIAL=str(st_c.get("partial", 0)), ST_OPEN=str(st_c.get("open", 0)), ST_DEC=str(st_c.get("needs", 0)),
                 NPROBS=str(len(probs)), TOOLS=", ".join(f"<code>{t}</code>" for t in tool_names), KB=", ".join(f"<code>{k}</code>" for k in kb),
                 CSV=", ".join(f"{k}: {v} rows" for k, v in csvrows.items())).items():
    out = out.replace("{{" + k + "}}", v)
left = re.findall(r"\{\{\w+\}\}", out)
assert not left, left
dst = os.path.join(M, "..", "medai", "COMPLETE_MEDICAL_AI_BIOMARKER_ARCHITECTURE_AND_ROADMAP.html")
open(os.path.join(M, "COMPLETE_MEDICAL_AI_BIOMARKER_ARCHITECTURE_AND_ROADMAP.html"), "w", encoding="utf-8").write(out)
print(json.dumps(C)); print(st_c)
