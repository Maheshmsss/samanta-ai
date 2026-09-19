"""
API routes for Samanta AI.

Endpoints:
    POST /api/analyze           - analyze a PDF upload or raw text
    GET  /api/analysis/{id}     - retrieve a previously computed analysis
    GET  /api/health            - health + AI provider status
    GET  /api/guidelines        - list the local accessibility guideline knowledge base
"""
import json
import logging
import os
import re
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.analysis import Analysis, Barrier, Guideline
from app.schemas.analysis import (
    AnalysisResponse,
    BarrierResponse,
    GuidelineResponse,
    HealthResponse,
    SimplificationSuggestion,
)
from app.services import ai_service, pdf_service, rag_service, scoring_service

logger = logging.getLogger("samanta.api")
router = APIRouter(prefix="/api", tags=["samanta"])

ALLOWED_EXTENSIONS = {".pdf"}


def _sanitize_filename(filename: str) -> str:
    """Keep only safe characters in a filename for storage/display."""
    base = os.path.basename(filename or "document")
    base = re.sub(r"[^A-Za-z0-9._\- ]", "_", base)
    return base[:200] if base else "document"


def _to_analysis_response(analysis: Analysis) -> AnalysisResponse:
    barriers = [BarrierResponse.model_validate(b) for b in analysis.barriers]
    try:
        missing_information = json.loads(analysis.missing_information_json or "[]")
    except (json.JSONDecodeError, TypeError):
        missing_information = []
    try:
        raw_suggestions = json.loads(analysis.simplification_suggestions_json or "[]")
        simplification_suggestions = [SimplificationSuggestion(**s) for s in raw_suggestions]
    except (json.JSONDecodeError, TypeError):
        simplification_suggestions = []
    return AnalysisResponse(
        analysis_id=analysis.id,
        filename=analysis.filename,
        input_type=analysis.input_type,
        score=analysis.score,
        score_label=scoring_service.score_label(analysis.score),
        summary=analysis.summary,
        overall_reasoning=analysis.overall_reasoning,
        confidence=analysis.confidence,
        ai_mode=analysis.ai_mode,
        barriers=barriers,
        missing_information=missing_information,
        simplification_suggestions=simplification_suggestions,
        extracted_text_preview=(analysis.extracted_text[:600] + "...") if len(analysis.extracted_text) > 600 else analysis.extracted_text,
        created_at=analysis.created_at,
    )


@router.get("/health", response_model=HealthResponse)
def health_check():
    settings = get_settings()
    return HealthResponse(
        status="ok",
        ai_provider=settings.AI_PROVIDER,
        demo_mode=settings.is_demo_mode,
    )


@router.get("/guidelines", response_model=list[GuidelineResponse])
def get_guidelines(db: Session = Depends(get_db)):
    rag_service.seed_guidelines(db)
    guidelines = db.query(Guideline).all()
    return [GuidelineResponse.model_validate(g) for g in guidelines]


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze(
    file: Optional[UploadFile] = File(default=None),
    text: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rag_service.seed_guidelines(db)

    extracted_text = ""
    input_type = "text"
    filename = None

    if file is not None:
        input_type = "pdf"
        filename = _sanitize_filename(file.filename or "document.pdf")
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail="Only PDF files are supported. Please upload a .pdf file or paste text instead.")

        file_bytes = await file.read()
        if len(file_bytes) > settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=400,
                detail=f"The file is too large. Maximum allowed size is {settings.MAX_UPLOAD_SIZE_MB}MB.",
            )
        try:
            result = pdf_service.extract_text_from_pdf_bytes(file_bytes)
        except pdf_service.PDFExtractionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        extracted_text = pdf_service.clean_text(result.text)
    elif text is not None and text.strip():
        extracted_text = pdf_service.clean_text(text)
    else:
        raise HTTPException(status_code=400, detail="Please upload a PDF file or paste some text to analyze.")

    if len(extracted_text.split()) < 5:
        raise HTTPException(
            status_code=400,
            detail="There isn't enough text to analyze. Please provide a document with at least a few sentences.",
        )

    try:
        ai_output, ai_mode = ai_service.analyze_document(extracted_text, db)
    except Exception as exc:  # noqa: BLE001 - never let an AI failure crash the API
        logger.exception("Unexpected error during AI analysis")
        raise HTTPException(status_code=500, detail="Something went wrong while analyzing the document. Please try again.") from exc

    score = scoring_service.calculate_score(ai_output.barriers)

    analysis = Analysis(
        filename=filename,
        input_type=input_type,
        extracted_text=extracted_text,
        score=score,
        summary=ai_output.document_summary,
        overall_reasoning=ai_output.overall_reasoning,
        confidence=ai_output.confidence,
        ai_mode=ai_mode,
        missing_information_json=json.dumps(ai_output.missing_information),
        simplification_suggestions_json=json.dumps(
            [s.model_dump() for s in ai_output.simplification_suggestions]
        ),
    )
    db.add(analysis)
    db.flush()

    for barrier in ai_output.barriers:
        db.add(Barrier(
            analysis_id=analysis.id,
            category=barrier.category if isinstance(barrier.category, str) else barrier.category.value,
            severity=barrier.severity if isinstance(barrier.severity, str) else barrier.severity.value,
            title=barrier.title,
            description=barrier.description,
            evidence=barrier.evidence,
            recommendation=barrier.recommendation,
        ))
    db.commit()
    db.refresh(analysis)

    return _to_analysis_response(analysis)


@router.get("/analysis/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(analysis_id: str, db: Session = Depends(get_db)):
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return _to_analysis_response(analysis)
