"""
Samanta AI - FastAPI application entrypoint.

Run locally with:
    uvicorn app.main:app --reload --port 8000
"""
import asyncio
import contextlib
import logging
import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router as api_router
from app.config import get_settings
from app.database import SessionLocal, init_db
from app.logging_config import configure_logging
from app.services import capability_service, observability, rag_service
from app.services.metrics import metrics
from app.services.rate_limit import SlidingWindowLimiter

settings = get_settings()
configure_logging(settings.LOG_LEVEL)
# Safe tracing defaults are set before any LangSmith/LangChain client can initialize.
observability.configure_privacy_safe_tracing()
logger = logging.getLogger("samanta.main")

REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


async def _cleanup_loop(interval_seconds: int) -> None:
    interval = max(10, interval_seconds)
    while True:
        await asyncio.sleep(interval)
        try:
            await asyncio.to_thread(_purge_expired_once)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            logger.exception("Expired report cleanup failed.")


def _purge_expired_once() -> int:
    db = SessionLocal()
    try:
        return capability_service.purge_expired_analyses(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    observability.configure_privacy_safe_tracing()
    await asyncio.to_thread(init_db)
    db = SessionLocal()
    try:
        inserted = rag_service.seed_guidelines(db)
        if inserted:
            logger.info("Seeded %s accessibility guidelines into the database.", inserted)
        deleted = capability_service.purge_expired_analyses(db)
        if deleted:
            logger.info("Purged %s expired report(s) at startup.", deleted)
    finally:
        db.close()

    cleanup_task = asyncio.create_task(_cleanup_loop(settings.CLEANUP_INTERVAL_SECONDS))
    mode = (
        "DEMO MODE (deterministic checks, no API key needed)"
        if settings.is_demo_mode
        else f"provider mode ({settings.requested_provider}, model={settings.active_model_name})"
    )
    logger.info("Samanta AI backend started. AI mode: %s", mode)
    try:
        yield
    finally:
        cleanup_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await cleanup_task


app = FastAPI(
    title="Samanta AI",
    description=(
        "AI-Powered Inclusion & Accessibility Gap Auditor. "
        "Analyzes public/community service documents and identifies barriers "
        "that may make information difficult to understand or access. "
        "This system identifies problems in the SERVICE and DOCUMENT - it does not judge people."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.state.analyze_limiter = SlidingWindowLimiter(settings.RATE_LIMIT_ANALYZE_PER_MINUTE, 60)
app.state.general_limiter = SlidingWindowLimiter(settings.RATE_LIMIT_GENERAL_PER_MINUTE, 60)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    incoming_id = request.headers.get("X-Request-ID", "")
    request_id = incoming_id if REQUEST_ID_PATTERN.match(incoming_id) else uuid.uuid4().hex
    request.state.request_id = request_id

    path = request.url.path
    if settings.RATE_LIMIT_ENABLED and path.startswith("/api") and path not in {
        "/api/health",
        "/api/ready",
        "/api/metrics",
    }:
        client_key = request.client.host if request.client else "unknown"
        allowed, retry_after = request.app.state.general_limiter.check(client_key)
        if not allowed:
            metrics.increment("rate_limited_total")
            response = JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please wait and try again."},
            )
            response.headers["Retry-After"] = str(retry_after)
            response.headers["X-Request-ID"] = request_id
            response.headers["Cache-Control"] = "no-store"
            return response

    started = time.monotonic()
    try:
        response = await call_next(request)
    except Exception:  # noqa: BLE001 - never leak internals
        logger.exception(
            "Unhandled error on request",
            extra={"request_id": request_id, "method": request.method, "path": path},
        )
        response = JSONResponse(
            status_code=500,
            content={"detail": "An unexpected error occurred. Please try again.", "request_id": request_id},
        )

    duration_ms = int((time.monotonic() - started) * 1000)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if path.startswith("/api/analysis"):
        response.headers["Cache-Control"] = "no-store"
    logger.info(
        "Request completed",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    metrics.increment("http_requests_total")
    metrics.observe_latency("http_request", duration_ms)
    return response


# Registered after the request middleware so CORS headers wrap even error responses.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Report-Token", "X-Request-ID"],
)

app.include_router(api_router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", None)
    logger.exception(
        "Unhandled error",
        extra={"request_id": request_id, "method": request.method, "path": request.url.path},
    )
    content = {"detail": "An unexpected error occurred. Please try again."}
    if request_id:
        content["request_id"] = request_id
    return JSONResponse(status_code=500, content=content)


@app.get("/")
def root():
    return {
        "message": "Samanta AI backend is running.",
        "docs": "/docs",
        "health": "/api/health",
        "ready": "/api/ready",
    }
