r"""Generate the local, licence-safe knowledge base from repository data.

All generated text is derived from fields in medai/registry/BIOMARKER_REGISTRY.json and
medai/models/MODEL_REGISTRY.json (repository-authored data); no third-party text is copied.
Run:  .venv\Scripts\python.exe -m medai.chat.build_knowledge
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KB = Path(__file__).resolve().parent / "knowledge"
BIO = ROOT / "medai" / "registry" / "BIOMARKER_REGISTRY.json"
MOD = ROOT / "medai" / "models" / "MODEL_REGISTRY.json"


def _header(doc_id: str, title: str, source: str, version: str) -> str:
    return (f"---\ndoc_id: {doc_id}\ntitle: {title}\nsource: {source}\nversion: {version}\n"
            f"licence: internal, derived from repository data (no third-party text)\n---\n\n# {title}\n\n")


def _ranges(b: dict) -> str:
    out = []
    for r in b.get("reference_ranges") or []:
        if r.get("low") is None and r.get("high") is None:
            continue
        sex = r.get("sex") or "all"
        lo, hi = r.get("low"), r.get("high")
        span = f"<= {hi}" if lo is None else (f">= {lo}" if hi is None else f"{lo}-{hi}")
        out.append(f"{span} {r.get('unit') or ''} (sex: {sex}, age {r.get('age_min')}-{r.get('age_max')}; repo source {r.get('source')})")
    return "; ".join(out) or "no reference range recorded in the repository registry"


def build() -> list[str]:
    reg = json.loads(BIO.read_text(encoding="utf-8"))
    ver = str(reg.get("version", "unknown"))
    by_spec: dict[str, list[dict]] = defaultdict(list)
    for b in reg["biomarkers"]:
        for s in b.get("specialties") or ["General"]:
            by_spec[s].append(b)
    written = []
    for spec, items in sorted(by_spec.items()):
        slug = "biomarkers_" + "".join(c if c.isalnum() else "_" for c in spec.lower()).strip("_")
        text = _header(slug, f"Biomarkers - {spec}", "medai/registry/BIOMARKER_REGISTRY.json", ver)
        text += (f"Registry-derived summaries of biomarkers mapped to {spec}. Reference ranges come from the "
                 "repository registry and may differ from the range printed on a lab report; the report's own "
                 "range takes precedence. None of these entries is a diagnosis.\n\n")
        for b in items:
            names = ", ".join(dict.fromkeys((b.get("abbreviations") or []) + (b.get("aliases") or [])))
            fl = b.get("flags") or {}
            text += f"## {b['name']} [{b['id']}]\n\n"
            text += f"- Biomarker id: {b['id']}\n- Also called: {names or 'n/a'}\n"
            text += f"- Canonical unit: {(b.get('units') or {}).get('canonical') or 'not recorded'}\n"
            text += f"- Reference range(s): {_ranges(b)}\n"
            text += f"- Specialties: {', '.join(b.get('specialties') or [])}\n"
            text += f"- Associated conditions (association, not diagnosis): {', '.join(b.get('conditions') or []) or 'none recorded'}\n"
            text += f"- Used by platform models: {', '.join(b.get('models') or []) or 'none'}\n"
            if spec == "Oncology" or "tumor" in (fl.get("note") or "").lower():
                text += "- Note: tumour markers are descriptive only; an elevated or normal value can neither confirm nor exclude cancer.\n"
            if fl.get("needs_medical_validation"):
                text += "- Registry flag: needs medical validation.\n"
            if fl.get("note"):
                text += f"- Registry note: {fl['note']}\n"
            text += "\n"
        (KB / f"{slug}.md").write_text(text, encoding="utf-8")
        written.append(slug)

    models = json.loads(MOD.read_text(encoding="utf-8"))
    text = _header("model_cards", "Platform model cards and limitations", "medai/models/MODEL_REGISTRY.json + MODEL_AUDIT.md", "wave-1")
    for m in models:
        text += f"## {m['name']} [{m['id']}]\n\n- Type: {m.get('type')}\n- Target: {m.get('target')}\n"
        text += f"- Validation status: {m.get('validation_status')}\n"
        text += "- Limitations:\n" + "".join(f"  - {x}\n" for x in m.get("limitations") or [])
        text += f"- Not to be used for: {', '.join(m.get('unsupported_uses') or [])}\n\n"
    (KB / "model_cards.md").write_text(text, encoding="utf-8")
    written.append("model_cards")
    return written


if __name__ == "__main__":
    print(build())
