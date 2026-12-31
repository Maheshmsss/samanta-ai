"""
AI analysis service and provider orchestration.

Providers:
  - deterministic: offline rule-based checks (always available, never mislabeled)
  - groq: primary LLM via langchain-groq ChatGroq with strict structured output
  - legacy_llm: retained OpenAI-compatible Chat Completions adapter

Every result carries explicit provenance. A fallback is always recorded as
`actual_provider="deterministic"`, `fallback_flag=True`, with a safe reason
code. Deterministic findings are always computed and retained when an LLM is
used, so a severe rule-based finding can never be silently dropped.
"""
import logging
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from app.ai import deterministic
from app.ai.base import ProviderResult
from app.ai.deterministic import (
    SIMPLE_REPLACEMENTS,
    generate_simplification_suggestions,
)
from app.ai.errors import ProviderError, classify_exception
from app.ai.groq_provider import GroqProvider
from app.ai.legacy_provider import (
    LegacyOpenAICompatibleProvider,
    legacy_call_chat,
    to_legacy_analysis_output,
)
from app.config import get_settings
from app.schemas.analysis import (
    AIAnalysisOutput,
    AssessmentStatus,
    BarrierFinding,
    EvidenceStrength,
    SimplificationSuggestion,
)
from app.services import observability, rag_service
from app.services.metrics import metrics

logger = logging.getLogger("samanta.ai_service")

DETERMINISTIC_MODEL_NAME = "deterministic-rules-v1"


@dataclass
class AnalysisRun:
    output: AIAnalysisOutput
    requested_provider: str
    actual_provider: str
    model_name: str
    fallback_flag: bool
    fallback_reason: Optional[str]
    analysis_status: str
    provider_latency_ms: Optional[int]
    token_usage: Optional[Dict[str, int]] = None
    checks: List[Dict[str, str]] = field(default_factory=list)

    @property
    def ai_mode(self) -> str:
        """Legacy compatibility value: mock, groq, or llm."""
        if self.actual_provider == "deterministic":
            return "mock"
        if self.actual_provider == "legacy_llm":
            return "llm"
        return self.actual_provider


def _mock_analyze(text: str, db) -> AIAnalysisOutput:
    """Backwards-compatible deterministic provider entry point."""
    output, _checks = deterministic.analyze_deterministically(text, db)
    return output


def _build_summary(text: str, stats) -> str:
    return deterministic._build_summary(text, stats)


def _generate_simplification_suggestions(text: str, max_suggestions: int = 3) -> List[SimplificationSuggestion]:
    return generate_simplification_suggestions(text, max_suggestions=max_suggestions)


def _normalize_for_match(value: str) -> str:
    value = value.strip().strip("\"'“”‘’").casefold()
    return re.sub(r"\s+", " ", value).strip()


def _evidence_matches_document(evidence: str, text: str) -> bool:
    """Verify a quoted evidence string actually appears in the source text."""
    normalized_text = _normalize_for_match(text)
    fragments = [f for f in re.split(r"\.\.\.|…", evidence) if f.strip()]
    if not fragments:
        return False
    for fragment in fragments:
        candidate = _normalize_for_match(fragment)
        if len(candidate) < 3 or candidate not in normalized_text:
            return False
    return True


def _assign_finding_ids(barriers: List[BarrierFinding]) -> None:
    for barrier in barriers:
        if not barrier.finding_id:
            barrier.finding_id = f"f-{uuid.uuid4().hex[:12]}"


def _enrich_llm_findings(
    barriers: List[BarrierFinding],
    text: str,
    db,
    provider_name: str,
) -> Tuple[List[BarrierFinding], int]:
    """Verify evidence and citations, set inference metadata, enforce honesty."""
    accepted: List[BarrierFinding] = []
    rejected_for_evidence = 0
    detection_method = f"llm:{provider_name}"
    for barrier in barriers:
        raw_evidence = (barrier.evidence or "").strip()
        # Model findings must be traceable to a verifiable quote in the source
        # document. Missing or fabricated evidence is rejected rather than
        # presented as a supported barrier.
        if not raw_evidence or not _evidence_matches_document(raw_evidence, text):
            rejected_for_evidence += 1
            continue
        valid_refs = rag_service.validate_guideline_references(db, barrier.guideline_references)
        accepted.append(
            barrier.model_copy(
                update={
                    "evidence": raw_evidence,
                    "evidence_strength": EvidenceStrength.weak,
                    "assessment_status": AssessmentStatus.inferred,
                    "detection_method": detection_method,
                    "check_id": None,
                    "location": "document-wide",
                    "guideline_references": valid_refs,
                }
            )
        )
    return accepted, rejected_for_evidence


def _merge_outputs(
    deterministic_output: AIAnalysisOutput,
    llm_output: AIAnalysisOutput,
    text: str,
    db,
    provider_name: str,
) -> Tuple[AIAnalysisOutput, int]:
    """Keep all deterministic findings and add verified, non-duplicate LLM findings."""
    llm_barriers, rejected = _enrich_llm_findings(llm_output.barriers, text, db, provider_name)

    merged = list(deterministic_output.barriers)
    seen = {
        (b.category.value if hasattr(b.category, "value") else str(b.category), b.title.strip().casefold())
        for b in merged
    }
    for barrier in llm_barriers:
        key = (
            barrier.category.value if hasattr(barrier.category, "value") else str(barrier.category),
            barrier.title.strip().casefold(),
        )
        if key in seen:
            continue
        seen.add(key)
        merged.append(barrier)

    missing: List[str] = list(deterministic_output.missing_information)
    seen_missing = {m.strip().casefold() for m in missing}
    for item in llm_output.missing_information:
        normalized = item.strip().casefold()
        if item.strip() and normalized not in seen_missing:
            seen_missing.add(normalized)
            missing.append(item.strip())

    suggestions: List[SimplificationSuggestion] = list(deterministic_output.simplification_suggestions)
    seen_suggestions = {s.original.strip().casefold() for s in suggestions}
    for suggestion in llm_output.simplification_suggestions:
        key = suggestion.original.strip().casefold()
        if key not in seen_suggestions and len(suggestions) < 6:
            seen_suggestions.add(key)
            suggestions.append(suggestion)

    reasoning = llm_output.overall_reasoning.strip()
    reasoning += (
        " Deterministic checks were also run and their findings are retained alongside the model findings."
    )
    if rejected:
        reasoning += (
            f" {rejected} model finding(s) were discarded because their quoted evidence was missing or not found in the document."
        )

    payload = AIAnalysisOutput(
        document_summary=llm_output.document_summary or deterministic_output.document_summary,
        barriers=merged,
        missing_information=missing,
        simplification_suggestions=suggestions,
        overall_reasoning=reasoning,
        confidence=None,
    )
    return payload, rejected


def analyze_document_detailed(text: str, db, request_id: Optional[str] = None) -> AnalysisRun:
    """Run deterministic checks plus the requested provider, with honest provenance."""
    settings = get_settings()
    requested = settings.requested_provider

    deterministic_output, checks = deterministic.analyze_deterministically(text, db)
    _assign_finding_ids(deterministic_output.barriers)

    lookup = {
        "deterministic": ("deterministic", DETERMINISTIC_MODEL_NAME),
        "groq": ("groq", settings.GROQ_MODEL.strip() or "unknown"),
        "legacy_llm": ("legacy_llm", settings.LLM_MODEL.strip() or "unknown"),
    }

    if requested == "deterministic":
        run = AnalysisRun(
            output=deterministic_output,
            requested_provider=requested,
            actual_provider="deterministic",
            model_name=DETERMINISTIC_MODEL_NAME,
            fallback_flag=False,
            fallback_reason=None,
            analysis_status="completed",
            provider_latency_ms=None,
            token_usage=None,
            checks=checks,
        )
        _record_observability(run, request_id)
        return run

    if requested not in lookup:
        return _fallback_run(
            deterministic_output,
            checks,
            requested="unknown",
            reason="invalid_provider_configuration",
            latency_ms=None,
            request_id=request_id,
        )

    guidance = rag_service.build_guidance_context(db, rag_service.ALL_GUIDELINE_CATEGORIES)
    provider = GroqProvider(settings) if requested == "groq" else LegacyOpenAICompatibleProvider(settings)
    started = time.monotonic()
    try:
        result: ProviderResult = provider.analyze(text, guidance)
    except Exception as exc:  # noqa: BLE001 - every failure becomes typed provenance
        error = classify_exception(exc) if not isinstance(exc, ProviderError) else exc
        latency_ms = int((time.monotonic() - started) * 1000)
        logger.warning(
            "Provider call failed; using deterministic fallback.",
            extra={"request_id": request_id or "-"},
        )
        logger.info(
            "Provider failure metadata: requested=%s code=%s latency_ms=%s",
            requested,
            error.code,
            latency_ms,
        )
        return _fallback_run(
            deterministic_output,
            checks,
            requested=requested,
            reason=error.code,
            latency_ms=latency_ms,
            request_id=request_id,
        )

    merged_output, _rejected = _merge_outputs(
        deterministic_output,
        result.output,
        text,
        db,
        result.actual_provider,
    )
    _assign_finding_ids(merged_output.barriers)

    run = AnalysisRun(
        output=merged_output,
        requested_provider=requested,
        actual_provider=result.actual_provider,
        model_name=result.model_name,
        fallback_flag=False,
        fallback_reason=None,
        analysis_status="completed",
        provider_latency_ms=result.latency_ms,
        token_usage=result.token_usage,
        checks=checks,
    )
    _record_observability(run, request_id)
    return run


def _fallback_run(
    deterministic_output: AIAnalysisOutput,
    checks: List[Dict[str, str]],
    *,
    requested: str,
    reason: str,
    latency_ms: Optional[int],
    request_id: Optional[str],
) -> AnalysisRun:
    fallback = deterministic_output.model_copy(deep=True)
    _assign_finding_ids(fallback.barriers)
    note = (
        "Note: the requested AI provider was not used or did not return a usable response "
        f"(reason: {reason}). This result was generated using Samanta AI's deterministic "
        "offline analysis instead (DEMO MODE). "
    )
    fallback.overall_reasoning = note + fallback.overall_reasoning
    run = AnalysisRun(
        output=fallback,
        requested_provider=requested,
        actual_provider="deterministic",
        model_name=DETERMINISTIC_MODEL_NAME,
        fallback_flag=True,
        fallback_reason=reason,
        analysis_status="completed_with_fallback",
        provider_latency_ms=latency_ms,
        token_usage=None,
        checks=checks,
    )
    metrics.increment("analysis_fallbacks_total")
    _record_observability(run, request_id)
    return run


def _record_observability(run: AnalysisRun, request_id: Optional[str]) -> None:
    metrics.increment("analysis_total")
    if run.actual_provider == "deterministic":
        metrics.increment("analysis_deterministic_total")
    else:
        metrics.increment("analysis_llm_total")
    if run.provider_latency_ms is not None:
        metrics.observe_latency(f"provider_{run.actual_provider}", run.provider_latency_ms)
    logger.info(
        "Analysis provider outcome actual=%s requested=%s model=%s fallback=%s reason=%s findings=%s",
        run.actual_provider,
        run.requested_provider,
        run.model_name,
        run.fallback_flag,
        run.fallback_reason,
        len(run.output.barriers),
    )
    metadata = {
        "requested_provider": run.requested_provider,
        "actual_provider": run.actual_provider,
        "model_name": run.model_name,
        "analysis_status": run.analysis_status,
        "fallback_flag": run.fallback_flag,
        "fallback_reason": run.fallback_reason,
        "provider_latency_ms": run.provider_latency_ms,
        "token_usage": run.token_usage,
        "coverage_percent": None,
        "finding_count": len(run.output.barriers),
        "request_id": request_id,
    }
    observability.record_provider_run(metadata)


# ---------------------------------------------------------------------------
# Legacy compatibility helpers (used by existing unit tests / older callers)
# ---------------------------------------------------------------------------

def _call_llm(text: str, guidance: str) -> dict:
    """Legacy OpenAI-compatible JSON call (monkeypatched by existing tests)."""
    return legacy_call_chat(get_settings(), text, guidance)


def _llm_analyze(text: str, db) -> AIAnalysisOutput:
    """Legacy helper that calls `_call_llm` and falls back to deterministic checks."""
    try:
        raw = _call_llm(text, rag_service.build_guidance_context(db, rag_service.ALL_GUIDELINE_CATEGORIES))
        if isinstance(raw, dict):
            raw = dict(raw)
            raw.pop("confidence", None)
        return AIAnalysisOutput.model_validate(raw)
    except Exception as exc:  # noqa: BLE001 - preserve old never-crash behaviour
        code = classify_exception(exc).code
        logger.warning("Legacy LLM analysis failed or returned invalid data (%s). Falling back.", code)
        fallback = _mock_analyze(text, db)
        fallback.overall_reasoning = (
            "Note: the real AI provider was unavailable or returned an invalid response, "
            "so this result was generated using Samanta AI's offline demo analysis instead. "
            f"(reason: {code}) "
        ) + fallback.overall_reasoning
        return fallback


def analyze_document(text: str, db) -> tuple[AIAnalysisOutput, str]:
    """Legacy tuple API returning (result, ai_mode_used) with honest actual mode."""
    run = analyze_document_detailed(text, db)
    return run.output, run.ai_mode
