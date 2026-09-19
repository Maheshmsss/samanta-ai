"""
Samanta AI - FastAPI application entrypoint.

Run locally with:
    uvicorn app.main:app --reload --port 8000

Interactive API docs will be available at http://localhost:8000/docs
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router as api_router
from app.config import get_settings
from app.database import init_db, SessionLocal
from app.services.rag_service import seed_guidelines

settings = get_settings()

logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
logger = logging.getLogger("samanta.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        inserted = seed_guidelines(db)
        if inserted:
            logger.info("Seeded %s accessibility guidelines into the database.", inserted)
    finally:
        db.close()
    mode = "DEMO MODE (mock AI, no API key needed)" if settings.is_demo_mode else f"LIVE MODE ({settings.LLM_MODEL})"
    logger.info("Samanta AI backend started. AI mode: %s", mode)
    yield


app = FastAPI(
    title="Samanta AI",
    description=(
        "AI-Powered Inclusion & Accessibility Gap Auditor. "
        "Analyzes public/community service documents and identifies barriers "
        "that may make information difficult to understand or access. "
        "This system identifies problems in the SERVICE and DOCUMENT - it does not judge people."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred. Please try again."},
    )


@app.get("/")
def root():
    return {
        "message": "Samanta AI backend is running.",
        "docs": "/docs",
        "health": "/api/health",
    }
