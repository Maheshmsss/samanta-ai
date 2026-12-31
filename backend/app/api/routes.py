"""
API routes for Samanta AI.

Endpoints:
    POST   /api/analyze                        - analyze PDF/text; returns capability token once
    GET    /api/analysis/{id}                  - retrieve report (requires X-Report-Token)
    DELETE /api/analysis/{id}                  - delete report (requires X-Report-Token)
    POST   /api/analysis/{id}/improve          - fact-checked excerpt suggestion (capability required)
    GET    /api/health                         - liveness
    GET    /api/ready                          - readiness (database + provider config)
    GET    /api/guidelines                     - versioned Samanta guidance knowledge base
    GET    /api/metrics                        - in-process operational counters (no content)
"""
import asyncio
import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal, get_db
from app.models.analysis import Analysis, Barrier, Guideline, utcnow
from app.schemas.analysis import (
    AnalysisResponse,
    BarrierResponse,
    DeleteResponse,
    GuidelineReference,
    GuidelineResponse,
    HealthResponse,
    ImprovementRequest,
    ImprovementResponse,
    ReadinessResponse,
    SimplificationSuggestion,
)
from app.services import ai_service, capability_service, improvement_service, pdf_service, rag_service, scoring_service
from app.services.metrics import metrics

logger = logging.getLogger("samanta.api")
router = APIRouter(prefix="/api", tags=["samanta"])

ALLOWED_EXTENSIONS = {".pdf"}
CAPABILITY_HEADER = "X-Report-Token"
UPLOAD_CHUNK_BYTES = 64 * 1024


def _sanitize_filename(filename: str) -> str:
    """Keep only safe characters in a filename for storage/display."""
    base = os.path.basename((filename or "document").replace("\\", "/"))
    base = re.sub(r"[^A-Za-z0-9._\- ]", "_", base).strip(" .")
    return base[:200] if base else "document"


async def _read_upload_limited(upload: UploadFile, max_bytes: int) -> bytes:
    """Read an upload in bounded chunks and stop as soon as the limit is exceeded."""
    chunks: List[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(UPLOAD_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"The file is too large. Maximum allowed size is {get_settings().MAX_UPLOAD_SIZE_MB}MB.",
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _parse_json_list(raw: Optional[str]) -> List[Any]:
    try:
        value = json.loads(raw or "[]")
        return value if isinstance(value, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def _parse_json_dict(raw: Optional[str]) -> Dict[str, Any]:
    try:
        value = json.loads(raw or "{}")
        return value if isinstance(value, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}


def _to_analysis_response(
    analysis: Analysis,
    db: Session,
    *,
    capability_token: Optional[str] = None,
) -> AnalysisResponse:
    missing_information = _parse_json_list(analysis.missing_information_json)
    raw_suggestions = _parse_json_list(analysis.simplification_suggestions_json)
    simplification_suggestions = []
    for item in raw_suggestions:
        try:
            simplification_suggestions.append(SimplificationSuggestion(**item))
        except (TypeError, ValueError):
            continue

    raw_checks = _parse_json_list(analysis.checks_json)
    checks = []
    for item in raw_checks:
        if not isinstance(item, dict):
            continue
        checks.append(
            {
                "check_id": str(item.get("check_id", "")),
                "category": str(item.get("category", "")),
                "label": str(item.get("label", item.get("check_id", ""))),
                "status": str(item.get("status", "unable_to_determine")),
                "outcome": str(item.get("outcome", "unavailable")),
                "detail": item.get("detail"),
            }
        )

    # Collect all referenced guideline keys across barriers and resolve once.
    barrier_rows = list(analysis.barriers)
    all_keys: List[str] = []
    barrier_keys: Dict[str, List[str]] = {}
    for row in barrier_rows:
        keys = [str(k) for k in _parse_json_list(row.guideline_references_json)]
        barrier_keys[row.id] = keys
        all_keys.extend(keys)
    reference_map = rag_service.get_guideline_reference_map(db, all_keys)

    barriers: List[BarrierResponse] = []
    for row in sorted(barrier_rows, key=lambda b: (b.check_id or "zzz", b.finding_id or b.id)):
        references = []
        for key in barrier_keys.get(row.id, []):
            guideline = reference_map.get(key)
            if guideline is None:
                continue
            references.append(
                GuidelineReference(
                    key=guideline.key or key,
                    title=guideline.title,
                    category=guideline.category,
                    version=guideline.version or 1,
                    guidance_type=guideline.guidance_type or "samanta_guidance",
                    source=guideline.source,
                )
            )
        barriers.append(
            BarrierResponse(
                finding_id=row.finding_id or row.id,
                check_id=row.check_id,
                category=row.category,
                severity=row.severity,
                title=row.title,
                description=row.description,
                evidence=row.evidence,
                recommendation=row.recommendation,
                location=row.location,
                detection_method=row.detection_method,
                evidence_strength=row.evidence_strength,
                assessment_status=row.assessment_status or "inferred",
                guideline_references=references,
            )
        )

    coverage = float(analysis.coverage_percent or 0.0)
    if coverage >= 100.0:
        coverage_status = "complete"
    elif coverage >= scoring_service.COVERAGE_THRESHOLD_PERCENT:
        coverage_status = "partial"
    else:
        coverage_status = "limited"

    if analysis.score is None:
        score_label = "Limited assessment"
    else:
        score_label = scoring_service.score_label(analysis.score)

    requested_provider = analysis.requested_provider or "deterministic"
    actual_provider = analysis.actual_provider or (
        "deterministic" if analysis.ai_mode == "mock" else analysis.ai_mode
    )

    return AnalysisResponse(
        analysis_id=analysis.id,
        filename=analysis.filename,
        input_type=analysis.input_type,
        score=analysis.score,
        score_label=score_label,
        summary=analysis.summary,
        overall_reasoning=analysis.overall_reasoning,
        confidence=None,
        ai_mode=analysis.ai_mode,
        barriers=barriers,
        missing_information=missing_information,
        simplification_suggestions=simplification_suggestions,
        extracted_text_preview=(
            analysis.extracted_text[:600] + "..."
            if len(analysis.extracted_text or "") > 600
            else (analysis.extracted_text or "")
        ),
        created_at=analysis.created_at or utcnow(),
        requested_provider=requested_provider,
        actual_provider=actual_provider,
        model_name=analysis.model_name,
        fallback_flag=bool(analysis.fallback_flag),
        fallback_reason=analysis.fallback_reason,
        analysis_status=analysis.analysis_status or "completed",
        provider_latency_ms=analysis.provider_latency_ms,
        token_usage=_parse_json_dict(analysis.token_usage_json) or None,
        coverage_percent=coverage,
        assessed_checks=int(analysis.assessed_checks or 0),
        total_checks=int(analysis.total_checks or 12),
        coverage_status=coverage_status,
        checks=checks,
        capability_token=capability_token,
        expires_at=analysis.expires_at,
    )


def _authorized_analysis(db: Session, analysis_id: str, request: Request) -> Analysis:
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found or access denied.")
    if capability_service.is_expired(analysis):
        # Opportunistic cleanup of expired report and cascaded barriers.
        db.delete(analysis)
        db.commit()
        raise HTTPException(status_code=404, detail="Analysis not found or access denied.")
    token = request.headers.get(CAPABILITY_HEADER)
    if not capability_service.verify_capability(analysis, token):
        raise HTTPException(status_code=404, detail="Analysis not found or access denied.")
    return analysis


def _analyze_and_persist(
    extracted_text: str,
    filename: Optional[str],
    input_type: str,
    request_id: Optional[str],
) -> AnalysisResponse:
    settings = get_settings()
    db = SessionLocal()
    try:
        rag_service.seed_guidelines(db)
        run = ai_service.analyze_document_detailed(extracted_text, db, request_id=request_id)
        score_result = scoring_service.evaluate_score(run.output.barriers, run.checks)
        token, token_hash = capability_service.generate_capability_token()

        analysis = Analysis(
            filename=filename,
            input_type=input_type,
            extracted_text=extracted_text,
            score=score_result.score,
            summary=run.output.document_summary,
            overall_reasoning=run.output.overall_reasoning,
            confidence=None,
            ai_mode=run.ai_mode,
            missing_information_json=json.dumps(run.output.missing_information),
            simplification_suggestions_json=json.dumps(
                [s.model_dump() for s in run.output.simplification_suggestions]
            ),
            requested_provider=run.requested_provider,
            actual_provider=run.actual_provider,
            model_name=run.model_name,
            fallback_flag=run.fallback_flag,
            fallback_reason=run.fallback_reason,
            analysis_status=run.analysis_status,
            provider_latency_ms=run.provider_latency_ms,
            token_usage_json=json.dumps(run.token_usage or {}),
            coverage_percent=score_result.coverage_percent,
            assessed_checks=score_result.assessed_checks,
            total_checks=score_result.total_checks,
            checks_json=json.dumps(run.checks),
            capability_token_hash=token_hash,
            expires_at=capability_service.expiry_from_now(settings.REPORT_TTL_HOURS),
        )
        db.add(analysis)
        db.flush()

        for barrier in run.output.barriers:
            category = barrier.category if isinstance(barrier.category, str) else barrier.category.value
            severity = barrier.severity if isinstance(barrier.severity, str) else barrier.severity.value
            status = (
                barrier.assessment_status
                if isinstance(barrier.assessment_status, str)
                else barrier.assessment_status.value
            )
            strength = (
                barrier.evidence_strength
                if isinstance(barrier.evidence_strength, str)
                else (barrier.evidence_strength.value if barrier.evidence_strength else None)
            )
            db.add(
                Barrier(
                    analysis_id=analysis.id,
                    finding_id=barrier.finding_id,
                    check_id=barrier.check_id,
                    category=category,
                    severity=severity,
                    title=barrier.title,
                    description=barrier.description,
                    evidence=barrier.evidence,
                    recommendation=barrier.recommendation,
                    location=barrier.location,
                    detection_method=barrier.detection_method,
                    evidence_strength=strength,
                    assessment_status=status,
                    guideline_references_json=json.dumps(barrier.guideline_references),
                )
            )
        db.commit()
        db.refresh(analysis)
        return _to_analysis_response(analysis, db, capability_token=token)
    finally:
        db.close()


@router.get("/health", response_model=HealthResponse)
def health_check():
    settings = get_settings()
    return HealthResponse(
        status="ok",
        ai_provider=settings.AI_PROVIDER,
        requested_provider=settings.requested_provider,
        demo_mode=settings.is_demo_mode,
    )


@router.get("/ready", response_model=ReadinessResponse)
def readiness_check(db: Session = Depends(get_db)):
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:  # noqa: BLE001
        logger.exception("Readiness database check failed.")
        db_status = "unavailable"
    requested = settings.requested_provider
    provider_configured = (
        requested == "deterministic"
        or (requested == "groq" and bool(settings.GROQ_API_KEY.strip()))
        or (requested == "legacy_llm" and bool(settings.LLM_API_KEY.strip()))
    )
    payload = ReadinessResponse(
        status="ready" if db_status == "ok" else "not_ready",
        database=db_status,
        requested_provider=requested,
        provider_configured=provider_configured,
        model_name=settings.active_model_name,
    )
    if db_status != "ok":
        return JSONResponse(status_code=503, content=payload.model_dump())
    return payload


@router.get("/guidelines", response_model=list[GuidelineResponse])
def get_guidelines(db: Session = Depends(get_db)):
    rag_service.seed_guidelines(db)
    guidelines = db.query(Guideline).order_by(Guideline.key.asc()).all()
    return [GuidelineResponse.model_validate(g) for g in guidelines]


@router.get("/metrics")
def get_metrics():
    return {"service": "samanta-ai", "metrics": metrics.snapshot()}


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    text: Optional[str] = Form(default=None),
):
    settings = get_settings()
    request_id = getattr(request.state, "request_id", None)

    if settings.RATE_LIMIT_ENABLED:
        client_key = request.client.host if request.client else "unknown"
        allowed, retry_after = request.app.state.analyze_limiter.check(client_key)
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail="Too many analysis requests. Please wait and try again.",
                headers={"Retry-After": str(retry_after)},
            )

    extracted_text = ""
    input_type = "text"
    filename: Optional[str] = None

    if file is not None:
        input_type = "pdf"
        filename = _sanitize_filename(file.filename or "document.pdf")
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are supported. Please upload a .pdf file or paste text instead.",
            )
        file_bytes = await _read_upload_limited(file, settings.max_upload_size_bytes)
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    pdf_service.extract_text_from_pdf_bytes,
                    file_bytes,
                    settings.MAX_PDF_PAGES,
                ),
                timeout=settings.PDF_PROCESSING_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError as exc:
            raise HTTPException(
                status_code=408,
                detail="PDF processing timed out. Please try a smaller or simpler PDF, or paste the text instead.",
            ) from exc
        except pdf_service.PDFExtractionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        extracted_text = pdf_service.clean_text(result.text)
        if len(extracted_text) > settings.MAX_TEXT_LENGTH:
            raise HTTPException(
                status_code=413,
                detail="The extracted document text is too long to analyze. Please provide a shorter document.",
            )
    elif text is not None and text.strip():
        if len(text) > settings.MAX_TEXT_LENGTH:
            raise HTTPException(
                status_code=413,
                detail="The pasted text is too long to analyze. Please provide a shorter document.",
            )
        extracted_text = pdf_service.clean_text(text)
    else:
        raise HTTPException(
            status_code=400,
            detail="Please upload a PDF file or paste some text to analyze.",
        )

    if len(extracted_text.split()) < 5:
        raise HTTPException(
            status_code=400,
            detail="There isn't enough text to analyze. Please provide a document with at least a few sentences.",
        )

    try:
        return await asyncio.wait_for(
            asyncio.to_thread(
                _analyze_and_persist,
                extracted_text,
                filename,
                input_type,
                request_id,
            ),
            timeout=settings.AI_PROCESSING_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError as exc:
        logger.exception("Analysis processing timed out.")
        raise HTTPException(
            status_code=504,
            detail="Analysis took too long and was stopped. Please try again.",
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 - never expose internals
        logger.exception("Unexpected error during analysis")
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while analyzing the document. Please try again.",
        ) from exc


@router.get("/analysis/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(analysis_id: str, request: Request, db: Session = Depends(get_db)):
    analysis = _authorized_analysis(db, analysis_id, request)
    return _to_analysis_response(analysis, db)


@router.delete("/analysis/{analysis_id}", response_model=DeleteResponse)
def delete_analysis(analysis_id: str, request: Request, db: Session = Depends(get_db)):
    analysis = _authorized_analysis(db, analysis_id, request)
    db.delete(analysis)
    db.commit()
    metrics.increment("analysis_deleted_total")
    return DeleteResponse(deleted=True, analysis_id=analysis_id)


@router.post("/analysis/{analysis_id}/improve", response_model=ImprovementResponse)
def improve_analysis(
    analysis_id: str,
    payload: ImprovementRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    analysis = _authorized_analysis(db, analysis_id, request)
    barrier = None
    for row in analysis.barriers:
        if row.finding_id == payload.finding_id or row.id == payload.finding_id:
            barrier = row
            break
    if barrier is None:
        raise HTTPException(status_code=404, detail="Finding not found in this report.")
    return improvement_service.build_improvement_suggestion(analysis, barrier)
