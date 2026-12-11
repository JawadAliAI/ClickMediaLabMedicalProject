"""Upload validation: size, extension + magic-byte allowlist, filename sanitising.
Uploaded files are only ever parsed as data; nothing is executed."""
from __future__ import annotations
import io, os, re, zipfile

MAX_BYTES = 15 * 1024 * 1024
MAX_XLSX_UNCOMPRESSED = 100 * 1024 * 1024  # zip-bomb guard
ALLOWED = {".pdf": "pdf", ".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".csv": "csv", ".xlsx": "xlsx"}


class UploadError(ValueError):
    pass


def sanitize_filename(name: str | None) -> str:
    base = os.path.basename((name or "").replace("\\", "/"))
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base).lstrip(".")
    base = re.sub(r"_+", "_", base)[:120]
    return base or "upload"


def validate_upload(filename: str | None, data: bytes) -> tuple[str, str]:
    """Return (safe_filename, kind) or raise UploadError."""
    safe = sanitize_filename(filename)
    if not data:
        raise UploadError("Empty file")
    if len(data) > MAX_BYTES:
        raise UploadError("File exceeds 15 MB limit")
    ext = os.path.splitext(safe)[1].lower()
    kind = ALLOWED.get(ext)
    if not kind:
        raise UploadError(f"File type '{ext or 'none'}' not allowed (pdf, png, jpg, jpeg, csv, xlsx)")
    ok = {
        "pdf": data.startswith(b"%PDF-"),
        "png": data.startswith(b"\x89PNG\r\n\x1a\n"),
        "jpeg": data.startswith(b"\xff\xd8\xff"),
        "xlsx": data.startswith(b"PK\x03\x04") and _is_xlsx(data),
        "csv": _is_text(data),
    }[kind]
    if not ok:
        raise UploadError(f"File content does not match declared type '{ext}'")
    return safe, kind


def _is_xlsx(data: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = z.namelist()
            if "xl/workbook.xml" not in names or "[Content_Types].xml" not in names:
                return False
            if any(n.lower().endswith(".bin") and "vbaproject" in n.lower() for n in names):
                return False  # macro-enabled content rejected
            return sum(i.file_size for i in z.infolist()) <= MAX_XLSX_UNCOMPRESSED
    except zipfile.BadZipFile:
        return False


def _is_text(data: bytes) -> bool:
    head = data[:8192]
    if b"\x00" in head or head.startswith((b"%PDF", b"PK\x03\x04", b"\x89PNG", b"\xff\xd8\xff", b"MZ", b"\x7fELF")):
        return False
    try:
        head.decode("utf-8")
        return True
    except UnicodeDecodeError:
        try:
            head.decode("cp1252")
            return True
        except UnicodeDecodeError:
            return False
