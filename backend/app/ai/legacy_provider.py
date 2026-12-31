"""Legacy OpenAI-compatible Chat Completions adapter.

Preserved for existing deployments that configured LLM_API_KEY / LLM_API_BASE_URL
/ LLM_MODEL. New deployments should use the Groq provider.
"""
import json
import time

import httpx

from app.ai.base import ProviderResult
from app.ai.errors import ProviderError, classify_exception
from app.ai.groq_provider import to_analysis_output
from app.ai.prompts import build_system_prompt, build_user_prompt
from app.ai.schemas import LLMAnalysisOutput
from app.config import Settings
from app.schemas.analysis import AIAnalysisOutput


def parse_json_content(content: str) -> dict:
    content = (content or "").strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.lower().startswith("json"):
            content = content[4:]
    return json.loads(content)


def legacy_call_chat(settings: Settings, text: str, guidance: str) -> dict:
    """Perform one OpenAI-compatible Chat Completions call and parse JSON."""
    url = f"{settings.LLM_API_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": settings.LLM_MODEL,
        "messages": [
            {"role": "system", "content": build_system_prompt(guidance)},
            {"role": "user", "content": build_user_prompt(text)},
        ],
        "temperature": 0.2,
    }
    headers = {
        "Authorization": f"Bearer {settings.LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
                response = client.post(url, json=payload, headers=headers)
                if response.status_code == 429 or response.status_code >= 500:
                    raise httpx.HTTPStatusError(
                        "transient provider status",
                        request=response.request,
                        response=response,
                    )
                response.raise_for_status()
                data = response.json()
            content = data["choices"][0]["message"]["content"]
            return parse_json_content(content)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            status = getattr(getattr(exc, "response", None), "status_code", None)
            transient = status == 429 or (isinstance(status, int) and status >= 500) or isinstance(
                exc, (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError)
            )
            if not transient or attempt == 1:
                break
            time.sleep(0.2)
    assert last_error is not None
    raise classify_exception(last_error) from last_error


def to_legacy_analysis_output(raw: dict) -> AIAnalysisOutput:
    """Validate legacy JSON output, tolerating an omitted guideline_references list."""
    cleaned = dict(raw) if isinstance(raw, dict) else raw
    if isinstance(cleaned, dict):
        # The legacy contract previously allowed a self-reported confidence. Ignore it.
        cleaned.pop("confidence", None)
        barriers = cleaned.get("barriers")
        if isinstance(barriers, list):
            cleaned["barriers"] = [
                {**barrier, "guideline_references": barrier.get("guideline_references", [])}
                if isinstance(barrier, dict)
                else barrier
                for barrier in barriers
            ]
    try:
        parsed = LLMAnalysisOutput.model_validate(cleaned)
    except Exception as exc:  # noqa: BLE001
        raise classify_exception(exc) from exc
    return to_analysis_output(parsed)


class LegacyOpenAICompatibleProvider:
    actual_provider = "legacy_llm"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.model_name = settings.LLM_MODEL

    def analyze(self, text: str, guidance: str) -> ProviderResult:
        if not self.settings.LLM_API_KEY.strip():
            raise ProviderError("missing_credentials", "LLM_API_KEY is not configured.")
        if not self.model_name.strip():
            raise ProviderError("invalid_provider_configuration", "LLM_MODEL is empty.")
        started = time.monotonic()
        raw = legacy_call_chat(self.settings, text, guidance)
        latency_ms = int((time.monotonic() - started) * 1000)
        output = to_legacy_analysis_output(raw)
        return ProviderResult(
            output=output,
            actual_provider=self.actual_provider,
            model_name=self.model_name,
            latency_ms=latency_ms,
            token_usage=None,
        )
