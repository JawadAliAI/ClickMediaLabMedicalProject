"""Turn a validated file into candidate lab rows (pure functions, no storage).

Candidate row: {"name", "value", "unit", "ref", "date", "page", "raw_text", "structured"}
All strings, possibly empty. `structured` is True when the row came from a detected table
or spreadsheet column mapping (higher confidence than free-text regex lines)."""
from __future__ import annotations
import io, re
from .ocr import get_backend, OCR_UNAVAILABLE

HEADER_KEYS = {
    "name": ("test", "parameter", "investigation", "analyte", "biomarker", "description", "name", "component"),
    "value": ("result", "value", "observed", "reading"),
    "unit": ("unit",),
    "ref": ("reference", "range", "normal", "biological", "ref"),
    "date": ("date", "collected", "collection"),
}


def map_header(cells: list) -> dict[str, int] | None:
    mapping: dict[str, int] = {}
    for i, c in enumerate(cells):
        t = str(c or "").strip().lower()
        if not t:
            continue
        for field, keys in HEADER_KEYS.items():
            if field not in mapping and any(k in t for k in keys):
                # "Reference Range" must not be taken as the unit/name column etc.
                if field == "name" and any(k in t for k in ("range", "unit", "result")):
                    continue
                mapping[field] = i
                break
    return mapping if "name" in mapping and "value" in mapping else None


def rows_from_table(table: list[list], page: int | None, mapping: dict | None = None) -> list[dict]:
    """`mapping` lets a header-less continuation table (split across pages) reuse the last header."""
    out = []
    for row in table:
        cells = ["" if c is None else str(c).replace("\n", " ").strip() for c in row]
        if mapping is None:
            mapping = map_header(cells)
            continue
        if map_header(cells):  # repeated header
            continue
        get = lambda f: cells[mapping[f]] if f in mapping and mapping[f] < len(cells) else ""
        if not get("name") or not get("value"):
            continue
        out.append({"name": get("name"), "value": get("value"), "unit": get("unit"), "ref": get("ref"),
                    "date": get("date"), "page": page, "raw_text": " | ".join(cells), "structured": True})
    return out


VALUE_TOKEN = r"(?:[<>≤≥]=?\s*)?\d+(?:[.,]\d+)?|Positive|Negative|Non[- ]?Reactive|Reactive|Not Detected|Detected|Absent|Present|Nil|Trace"
LINE_RE = re.compile(
    rf"^(?P<name>[A-Za-z][A-Za-z0-9 .,'()/%\-]*?[A-Za-z)])\s*[:\-]?\s+(?P<value>{VALUE_TOKEN})\s*"
    r"(?P<unit>(?:[a-zA-Zµμ%/][\w/^%.µμ*]*(?:\s?/\s?\w+)?)?)\s*(?P<ref>.*)$", re.I)


def rows_from_text(text: str, page: int | None) -> list[dict]:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if len(line) < 4 or len(line) > 200:
            continue
        m = LINE_RE.match(line)
        if not m:
            continue
        name = m.group("name").strip()
        if re.search(r"\b(page|patient|age|sex|date|id|phone|ref\.? by|doctor|dr\.)\b", name, re.I) and len(name.split()) <= 3:
            continue
        ref = m.group("ref").strip()
        unit = m.group("unit").strip()
        out.append({"name": name, "value": m.group("value").strip(), "unit": unit, "ref": ref, "date": "",
                    "page": page, "raw_text": line, "structured": False})
    return out


def extract(kind: str, data: bytes) -> tuple[list[dict], str, list[str]]:
    """Return (candidate_rows, full_text, warnings)."""
    if kind == "pdf":
        return _pdf(data)
    if kind in ("csv", "xlsx"):
        return _sheet(kind, data)
    if kind in ("png", "jpeg"):
        return _image(data)
    return [], "", [f"Unsupported kind {kind}"]


def _pdf(data: bytes):
    import pdfplumber
    rows, texts, warnings, scanned_pages = [], [], [], []
    last_hdr = None
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        if len(pdf.pages) > 50:
            warnings.append("PDF has more than 50 pages; only the first 50 were processed")
        for pno, page in enumerate(pdf.pages[:50], start=1):
            text = page.extract_text() or ""
            texts.append(text)
            table_rows = []
            for tbl in page.extract_tables() or []:
                hdr = next((map_header([str(c or "") for c in r]) for r in tbl[:1]), None)
                if hdr:
                    last_hdr = (hdr, len(tbl[0]))
                    table_rows.extend(rows_from_table(tbl, pno))
                elif last_hdr and tbl and len(tbl[0]) == last_hdr[1]:
                    table_rows.extend(rows_from_table(tbl, pno, mapping=last_hdr[0]))
            if table_rows:
                rows.extend(table_rows)
            elif len(text.strip()) >= 20:
                rows.extend(rows_from_text(text, pno))
            else:
                scanned_pages.append(pno)
                ocr_text = _ocr_page(page, warnings)
                if ocr_text:
                    texts.append(ocr_text)
                    rows.extend(rows_from_text(ocr_text, pno))
    if scanned_pages:
        warnings.append(f"Pages without a text layer (scanned?): {scanned_pages}")
    return rows, "\n".join(texts), warnings


def _ocr_page(page, warnings) -> str:
    backend = get_backend()
    if backend is None:
        if OCR_UNAVAILABLE not in warnings:
            warnings.append(OCR_UNAVAILABLE)
        return ""
    buf = io.BytesIO()
    page.to_image(resolution=300).original.save(buf, format="PNG")
    warnings.append(f"Text obtained by OCR ({backend.name}); verify values carefully")
    return backend.image_to_text(buf.getvalue())


def _image(data: bytes):
    backend = get_backend()
    if backend is None:
        return [], "", [OCR_UNAVAILABLE]
    text = backend.image_to_text(data)
    return rows_from_text(text, 1), text, [f"Text obtained by OCR ({backend.name}); verify values carefully"]


def _sheet(kind: str, data: bytes):
    import pandas as pd
    warnings, rows, texts = [], [], []
    if kind == "csv":
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252")
        frames = {"csv": pd.read_csv(io.StringIO(text), dtype=str, header=None, keep_default_na=False)}
    else:
        frames = pd.read_excel(io.BytesIO(data), sheet_name=None, dtype=str, header=None, engine="openpyxl")
    for sheet, df in frames.items():
        table = df.fillna("").values.tolist()
        texts.append("\n".join(" ".join(map(str, r)) for r in table))
        # header may not be on the first row: find first row that maps
        start = next((i for i, r in enumerate(table[:30]) if map_header(r)), None)
        if start is None:
            warnings.append(f"Sheet '{sheet}': no recognisable header (need Test/Parameter and Result/Value columns)")
            continue
        rows.extend(rows_from_table(table[start:], None))
    return rows, "\n".join(texts), warnings
