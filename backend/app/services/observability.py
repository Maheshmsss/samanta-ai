"""Privacy-safe LangSmith tracing and metrics recording.

Mandatory privacy posture:
  * LANGSMITH_HIDE_INPUTS and LANGSMITH_HIDE_OUTPUTS are forced to "true" before
    any LangSmith client is created. They are not user-overridable because
    document text must never be sent to tracing.
  * Only whitelisted operational metadata is sent (provider, model, timing,
    status, fallback reason, token counts, coverage). No prompts, document
    text, generated text, filenames, evidence, or capability tokens.
"""
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from app.config import get_settings

logger = logging.getLogger("samanta.observability")

SAFE_METADATA_KEYS = {
    "requested_provider",
    "actual_provider",
    "model_name",
    "analysis_status",
    "fallback_flag",
    "fallback_reason",
    "provider_latency_ms",
    "token_usage",
    "coverage_percent",
    "assessed_checks",
    "total_checks",
    "finding_count",
    "request_id",
    "retrieval_guideline_count",
}


def configure_privacy_safe_tracing() -> None:
    """Force safe tracing defaults before any tracing client is initialized."""
    settings = get_settings()
    os.environ["LANGSMITH_HIDE_INPUTS"] = "true"
    os.environ["LANGSMITH_HIDE_OUTPUTS"] = "true"
    # Backwards-compatible aliases used by older LangChain versions.
    os.environ["LANGCHAIN_HIDE_INPUTS"] = "true"
    os.environ["LANGCHAIN_HIDE_OUTPUTS"] = "true"
    os.environ["LANGSMITH_TRACING"] = "true" if settings.langsmith_enabled else "false"
    os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
    os.environ["LANGSMITH_ENDPOINT"] = settings.LANGSMITH_ENDPOINT
    if settings.LANGSMITH_API_KEY:
        os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY


def safe_trace_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Whitelist metadata so accidental document content can never be traced."""
    safe: Dict[str, Any] = {}
    for key in SAFE_METADATA_KEYS:
        if key not in metadata or metadata[key] is None:
            continue
        value = metadata[key]
        if key == "token_usage":
            if isinstance(value, dict):
                safe[key] = {
                    str(k): int(v)
                    for k, v in value.items()
                    if str(k) in {"input_tokens", "output_tokens", "total_tokens"}
                    and isinstance(v, (int, float))
                }
            continue
        if isinstance(value, (str, int, float, bool)):
            safe[key] = value
    return safe


def record_provider_run(metadata: Dict[str, Any]) -> Optional[str]:
    """Record a metadata-only LangSmith run when tracing is explicitly enabled."""
    settings = get_settings()
    if not settings.langsmith_enabled:
        return None

    configure_privacy_safe_tracing()
    safe = safe_trace_metadata(metadata)
    run_id = uuid4()
    try:
        from langsmith import Client

        client = Client(
            api_key=settings.LANGSMITH_API_KEY,
            api_url=settings.LANGSMITH_ENDPOINT,
        )
        now = datetime.now(timezone.utc)
        # Empty inputs/outputs plus hide flags: only safe operational metadata leaves the process.
        client.create_run(
            id=run_id,
            name="samanta.provider.analysis",
            inputs={},
            outputs={},
            run_type="llm",
            project_name=settings.LANGSMITH_PROJECT,
            start_time=now,
            end_time=now,
            hide_inputs=True,
            hide_outputs=True,
            extra={"metadata": safe},
        )
        return str(run_id)
    except Exception as exc:  # noqa: BLE001 - tracing must never break analysis
        logger.warning("LangSmith trace could not be recorded (%s).", type(exc).__name__)
        return None
