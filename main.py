import time
import uuid
from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import JSONResponse
import os

app = FastAPI()

EMAIL = os.getenv("EMAIL", "your-email@example.com")
ALLOWED_ORIGIN = os.getenv("ALLOWED_ORIGIN", "https://your-allowed-origin.com")

CORS_HEADERS = {
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
    "Access-Control-Max-Age": "86400",
}


def origin_is_allowed(origin: str | None) -> bool:
    return origin is not None and origin.rstrip("/") == ALLOWED_ORIGIN.rstrip("/")


# ── Middleware: X-Request-ID and X-Process-Time ────────────────────────────────
@app.middleware("http")
async def add_custom_headers(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start = time.perf_counter()
    response: Response = await call_next(request)
    elapsed = time.perf_counter() - start
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = f"{elapsed:.6f}"
    return response


# ── CORS preflight ─────────────────────────────────────────────────────────────
@app.options("/stats")
async def stats_preflight(request: Request):
    origin = request.headers.get("origin")
    if origin_is_allowed(origin):
        headers = {
            "Access-Control-Allow-Origin": origin,
            **CORS_HEADERS,
        }
        return Response(status_code=204, headers=headers)
    # Reject: return no ACAO header
    return Response(status_code=403)


# ── Main endpoint ──────────────────────────────────────────────────────────────
@app.get("/stats")
async def stats(request: Request, values: str = Query(...)):
    origin = request.headers.get("origin")

    try:
        nums = [int(v.strip()) for v in values.split(",") if v.strip()]
    except ValueError:
        return JSONResponse(status_code=422, content={"error": "Invalid values"})

    if not nums:
        return JSONResponse(status_code=422, content={"error": "No values provided"})

    result = {
        "email": EMAIL,
        "count": len(nums),
        "sum": sum(nums),
        "min": min(nums),
        "max": max(nums),
        "mean": sum(nums) / len(nums),
    }

    headers = {}
    if origin_is_allowed(origin):
        headers["Access-Control-Allow-Origin"] = origin

    return JSONResponse(content=result, headers=headers)


# ── Health check ───────────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {"status": "ok"}