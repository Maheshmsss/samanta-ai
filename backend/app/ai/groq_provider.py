"""Groq provider using the current `langchain-groq` `ChatGroq` integration."""
import time
from typing import Dict, Optional

from app.ai.base import ProviderResult
from app.ai.errors import ProviderError, classify_exception
from app.ai.prompts import build_system_prompt, build_user_prompt
from app.ai.schemas import LLMAnalysisOutput
from app.config import Settings
from app.schemas.analysis import (
    AIAnalysisOutput,
    BarrierCategory,
    BarrierFinding,
    Severity,
    SimplificationSuggestion,
)


def _extract_token_usage(raw) -> Optional[Dict[str, int]]:
    usage = getattr(raw, "usage_metadata", None) or {}
    if not usage:
        metadata = getattr(raw, "response_metadata", None) or {}
        usage = metadata.get("token_usage") or metadata.get("usage") or {}
    if not isinstance(usage, dict):
        return None
    mapping = {
        "input_tokens": usage.get("input_tokens", usage.get("prompt_tokens")),
        "output_tokens": usage.get("output_tokens", usage.get("completion_tokens")),
        "total_tokens": usage.get("total_tokens"),
    }
    cleaned = {k: int(v) for k, v in mapping.items() if isinstance(v, (int, float))}
    return cleaned or None


def to_analysis_output(parsed: LLMAnalysisOutput) -> AIAnalysisOutput:
    """Convert strict model output into the shared internal schema.

    Model output cannot set provenance, evidence strength, assessment status,
    finding IDs, or scoring metadata.
    """
    barriers = [
        BarrierFinding(
            category=BarrierCategory(b.category.value),
            severity=Severity(b.severity.value),
            title=b.title,
            description=b.description,
            evidence=b.evidence or None,
            recommendation=b.recommendation or None,
            guideline_references=list(b.guideline_references),
        )
        for b in parsed.barriers
    ]
    return AIAnalysisOutput(
        document_summary=parsed.document_summary,
        barriers=barriers,
        missing_information=list(parsed.missing_information),
        simplification_suggestions=[
            SimplificationSuggestion(original=s.original, simplified=s.simplified)
            for s in parsed.simplification_suggestions
        ],
        overall_reasoning=parsed.overall_reasoning,
        confidence=None,
    )


class GroqProvider:
    """Primary LLM provider. Actual calls are mocked in the automated tests."""

    actual_provider = "groq"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.model_name = settings.GROQ_MODEL.strip()

    def _build_structured_model(self):
        from langchain_groq import ChatGroq

        llm = ChatGroq(
            model=self.model_name,
            api_key=self.settings.GROQ_API_KEY.strip(),
            temperature=0,
            timeout=self.settings.GROQ_TIMEOUT_SECONDS,
            max_retries=max(0, self.settings.GROQ_MAX_RETRIES),
            max_tokens=self.settings.GROQ_MAX_TOKENS,
        )
        return llm.with_structured_output(
            LLMAnalysisOutput,
            method="json_schema",
            include_raw=True,
            strict=True,
        )

    def analyze(self, text: str, guidance: str) -> ProviderResult:
        if not self.settings.GROQ_API_KEY.strip():
            raise ProviderError(
                "missing_credentials",
                "GROQ_API_KEY is not configured.",
            )
        if not self.model_name:
            raise ProviderError(
                "invalid_provider_configuration",
                "GROQ_MODEL is empty.",
            )

        system_prompt = build_system_prompt(guidance)
        user_prompt = build_user_prompt(text)
        started = time.monotonic()
        try:
            structured = self._build_structured_model()
            result = structured.invoke(
                [
                    ("system", system_prompt),
                    ("human", user_prompt),
                ]
            )
        except ProviderError:
            raise
        except Exception as exc:  # noqa: BLE001 - classified into safe reason codes
            raise classify_exception(exc) from exc

        latency_ms = int((time.monotonic() - started) * 1000)
        if not isinstance(result, dict) or "parsed" not in result:
            raise ProviderError("malformed_response", "Provider returned an unexpected payload.")

        parsed = result.get("parsed")
        parsing_error = result.get("parsing_error")
        if parsing_error is not None or parsed is None:
            if parsing_error is not None:
                error = classify_exception(parsing_error)
                if error.code == "provider_error":
                    error = ProviderError(
                        "schema_validation_failed",
                        "Provider output failed schema validation.",
                    )
                raise error
            raise ProviderError("malformed_response", "Provider returned no parsed structured output.")
        if isinstance(parsed, dict):
            try:
                parsed = LLMAnalysisOutput.model_validate(parsed)
            except Exception as exc:  # noqa: BLE001
                raise classify_exception(exc) from exc
        if not isinstance(parsed, LLMAnalysisOutput):
            raise ProviderError("schema_validation_failed", "Provider output failed schema validation.")

        return ProviderResult(
            output=to_analysis_output(parsed),
            actual_provider=self.actual_provider,
            model_name=self.model_name,
            latency_ms=latency_ms,
            token_usage=_extract_token_usage(result.get("raw")),
        )
