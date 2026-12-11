"""MedAI Suite gateway: serves the combined UI and proxies to the four backend services."""
import ast
import asyncio
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

CHAT_URL = os.getenv("CHAT_URL", "http://127.0.0.1:8010")
INSIGHT_URL = os.getenv("INSIGHT_URL", "http://127.0.0.1:8001")
BIO_XGB_URL = os.getenv("BIO_XGB_URL", "http://127.0.0.1:8002")
BIO_V2_URL = os.getenv("BIO_V2_URL", "http://127.0.0.1:8003")
AVATAR_URL = os.getenv("AVATAR_URL", "http://127.0.0.1:5173")

BACKENDS = {
    "chat": {"label": "AI Doctor Chat", "url": CHAT_URL, "ping": "/ping"},
    "insight": {"label": "Lab Insight (LLM)", "url": INSIGHT_URL, "ping": "/docs"},
    "bioage_xgb": {"label": "Bio-Age XGB", "url": BIO_XGB_URL, "ping": "/docs"},
    "bioage_v2": {"label": "Bio-Age v2", "url": BIO_V2_URL, "ping": "/"},
}

LONG = httpx.Timeout(180.0, connect=5.0)
app = FastAPI(title="MedAI Suite Gateway")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

# MedAI v2 API (/api/v2): mount from the repo root package `medai`.
import sys  # noqa: E402
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
try:
    import medai.api  # noqa: E402
    app.include_router(medai.api.router)
except Exception as _exc:  # keep legacy routes working even if v2 fails to import
    print(f"[gateway] medai v2 API not mounted: {_exc!r}")


from extract import router as extract_router  # noqa: E402
app.include_router(extract_router)
from history import router as history_router  # noqa: E402
app.include_router(history_router)


def down(name: str, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={"error": f"{BACKENDS[name]['label']} service is unavailable",
                 "service": name, "detail": type(exc).__name__},
    )


async def forward(name: str, method: str, path: str, *, request: Request | None = None,
                  json=None) -> Response:
    url = BACKENDS[name]["url"] + path
    try:
        async with httpx.AsyncClient(timeout=LONG) as client:
            if request is not None:
                headers = {k: v for k, v in request.headers.items()
                           if k.lower() in ("content-type", "accept")}
                r = await client.request(method, url, content=await request.body(),
                                         headers=headers, params=dict(request.query_params))
            else:
                r = await client.request(method, url, json=json)
    except (httpx.HTTPError, OSError) as exc:
        return down(name, exc)
    ctype = r.headers.get("content-type", "application/octet-stream")
    return Response(content=r.content, status_code=r.status_code, media_type=ctype.split(";")[0]
                    if "json" not in ctype else "application/json")


@app.get("/")
async def index():
    return FileResponse(HERE / "static" / "index.html")


@app.get("/api/config")
async def config():
    return {"avatar_url": AVATAR_URL}


@app.api_route("/api/chat/{path:path}", methods=["GET", "POST", "DELETE"])
async def chat_proxy(path: str, request: Request):
    return await forward("chat", request.method, "/" + path, request=request)


@app.get("/api/departments")
async def departments():
    return await forward("insight", "GET", "/departments")


@app.post("/api/insight")
async def insight(request: Request):
    return await forward("insight", "POST", "/predict", request=request)


@app.post("/api/biomarker-details")
async def biomarker_details(request: Request):
    return await forward("insight", "POST", "/biomarker-details", request=request)


@app.post("/api/bioage/xgb")
async def bioage_xgb(request: Request):
    return await forward("bioage_xgb", "POST", "/predict", request=request)


@app.post("/api/bioage/v2")
async def bioage_v2(request: Request):
    return await forward("bioage_v2", "POST", "/predict", request=request)


async def ping(name: str, cfg: dict):
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(3.0)) as client:
            r = await client.get(cfg["url"] + cfg["ping"])
        return name, {"label": cfg["label"], "url": cfg["url"], "up": r.status_code < 400,
                      "status_code": r.status_code}
    except (httpx.HTTPError, OSError):
        return name, {"label": cfg["label"], "url": cfg["url"], "up": False}


@app.get("/api/health")
async def health():
    results = dict(await asyncio.gather(*(ping(n, c) for n, c in BACKENDS.items())))
    return {"gateway": "up", "services": results,
            "all_up": all(s["up"] for s in results.values())}


_RANGES = None


@app.get("/api/ranges")
async def ranges():
    """Reference ranges read (statically, via AST) from the Insight API source file."""
    global _RANGES
    if _RANGES is None:
        try:
            src = (ROOT / "LLMSMedicalnsightAPIWithJSONRefRanges" / "app.py").read_text(encoding="utf-8")
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "ref" for t in node.targets):
                    val = node.value
                    if isinstance(val, ast.Call) and val.args:
                        val = val.args[0]
                    _RANGES = ast.literal_eval(val)
                    break
        except Exception:
            _RANGES = {}
    return _RANGES or {}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "9000")))
