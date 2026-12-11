"""Per-patient conversation history (CHAT-owned file chat.json in the patient's data dir)."""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path

MAX_TURNS = 20
_PID = re.compile(r"^p_[0-9a-f]{12}$")
_lock = threading.Lock()
_DEFAULT = Path(__file__).resolve().parents[1] / "data" / "patients"


def _patient_dir(pid: str) -> Path:
    if not _PID.match(pid or ""):
        raise ValueError("invalid patient id")
    base = os.getenv("MEDAI_CHAT_HISTORY_DIR")
    if base:
        return Path(base) / pid
    try:  # prefer CORE's data-dir helper if it exposes one
        from medai.core import store
        for name in ("patient_dir", "_patient_dir"):
            fn = getattr(store, name, None)
            if callable(fn):
                return Path(fn(pid))
        for name in ("PATIENTS_DIR", "DATA_DIR"):
            d = getattr(store, name, None)
            if d:
                d = Path(d)
                return (d if d.name == "patients" else d / "patients") / pid
    except Exception:
        pass
    return _DEFAULT / pid


def _file(pid: str) -> Path:
    return _patient_dir(pid) / "chat.json"


def load(pid: str) -> list[dict]:
    f = _file(pid)
    if not f.exists():
        return []
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("turns", [])[-MAX_TURNS * 2:]
    except Exception:
        return []


def append(pid: str, user: str, assistant: str) -> None:
    with _lock:
        turns = load(pid) + [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}]
        f = _file(pid)
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps({"turns": turns[-MAX_TURNS * 2:]}, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, f)
