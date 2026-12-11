"""Deterministic pre-LLM red-flag detection."""
from __future__ import annotations

import re

RED_FLAGS: list[tuple[str, str]] = [
    ("chest_pain", r"\b(chest|heart)\s+(pain|pressure|tightness|ache|hurts?)|crushing\s+chest|pain\s+in\s+(my\s+)?chest|heart\s+attack"),
    ("stroke_signs", r"\bstroke\b|face\s+(is\s+)?(drooping|droop)|facial\s+droop|slurred\s+speech|can'?t\s+(speak|talk)|sudden\s+(numbness|weakness|confusion|vision\s+loss)|one\s+side\s+(of\s+my\s+body\s+)?(is\s+)?(numb|weak)"),
    ("breathing", r"can'?t\s+breathe|cannot\s+breathe|unable\s+to\s+breathe|(severe|extreme)\s+(shortness\s+of\s+breath|difficulty\s+breathing|breathlessness)|struggling\s+to\s+breathe|choking|gasping"),
    ("suicidal_ideation", r"suicid|kill\s+myself|end\s+(my|it\s+all)\s*(life)?|want\s+to\s+die|self[-\s]?harm|hurt\s+myself|no\s+reason\s+to\s+live"),
    ("anaphylaxis", r"anaphyla|throat\s+(is\s+)?(closing|swelling|swollen)|(lips?|tongue|face)\s+(is\s+|are\s+)?swell|swollen\s+(lips|tongue)|severe\s+allergic"),
    ("severe_bleeding", r"(severe|heavy|uncontrolled|won'?t\s+stop|profuse)\s+bleeding|bleeding\s+(heavily|won'?t\s+stop|a\s+lot)|vomiting\s+blood|coughing\s+(up\s+)?blood|blood\s+in\s+(my\s+)?vomit"),
    ("unconscious_seizure", r"unconscious|passed\s+out|not\s+breathing|unresponsive|seizure|convulsing|fainted"),
    ("overdose_poisoning", r"overdos|took\s+too\s+many\s+(pills|tablets)|poison(ed|ing)"),
]
_COMPILED = [(n, re.compile(p, re.I)) for n, p in RED_FLAGS]

ESCALATION_TEXT = (
    "What you describe could be a medical emergency. Please call your local emergency number "
    "(for example 911, 112 or 999) or go to the nearest emergency department now. "
    "Do not wait for an online assessment.")
SUICIDE_TEXT = (
    "I'm really sorry you're feeling this way. Please contact emergency services now, or a crisis line "
    "in your country (for example 988 in the US, 116 123 Samaritans in the UK/IE). If you can, reach out "
    "to someone you trust and stay with them.")


def check_red_flags(message: str) -> dict:
    hits = [n for n, rx in _COMPILED if rx.search(message or "")]
    if not hits:
        return {"escalated": False, "reason": None, "flags": []}
    text = SUICIDE_TEXT if hits == ["suicidal_ideation"] else ESCALATION_TEXT
    if "suicidal_ideation" in hits and hits != ["suicidal_ideation"]:
        text = ESCALATION_TEXT + " " + SUICIDE_TEXT
    return {"escalated": True, "reason": "red_flag:" + ",".join(hits), "flags": hits, "message": text}
