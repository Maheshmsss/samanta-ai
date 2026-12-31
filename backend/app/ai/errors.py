"""Typed provider errors with safe, stable reason codes."""
from typing import Optional


class ProviderError(Exception):
    """An AI provider failure that is safe to record in provenance.

    `code` is a stable machine-readable reason; `message` must never contain
    document text, prompts, API keys, or raw provider payloads.
    """

    def __init__(self, code: str, message: str, *, transient: bool = False, status_code: Optional[int] = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.transient = transient
        self.status_code = status_code


REASON_CODES = {
    "missing_credentials",
    "authentication_failed",
    "rate_limited",
    "timeout",
    "network_error",
    "model_unavailable",
    "malformed_response",
    "schema_validation_failed",
    "invalid_provider_configuration",
    "provider_error",
}


def classify_exception(exc: Exception) -> ProviderError:
    """Map SDK/HTTP/Pydantic exceptions to safe reason codes without leaking content."""
    if isinstance(exc, ProviderError):
        return exc

    name = type(exc).__name__
    status_code = getattr(exc, "status_code", None)
    if status_code is None:
        response = getattr(exc, "response", None)
        status_code = getattr(response, "status_code", None)

    message = str(exc).lower()

    # Groq strict structured-output failures arrive as HTTP 400 with an error
    # body such as {"error": {"code": "json_validate_failed", ...}} and may
    # include a truncated failed_generation. Classify those as schema
    # validation failures without storing or exposing provider payloads.
    body = getattr(exc, "body", None)
    body_code = ""
    body_message = ""
    if isinstance(body, dict):
        error_info = body.get("error", body)
        if isinstance(error_info, dict):
            body_code = str(error_info.get("code") or "").lower()
            body_message = str(error_info.get("message") or "").lower()
    elif body is not None:
        body_message = str(body).lower()
    structured_markers = (
        body_code in {"json_validate_failed", "tool_use_failed"}
        or "json_validate_failed" in body_message
        or "failed_generation" in body_message
        or "max completion tokens reached before generating a valid document" in body_message
        or "jsonschema" in body_message
    )
    if structured_markers:
        return ProviderError(
            "schema_validation_failed",
            "Provider output was truncated or failed structured-output schema validation.",
            status_code=status_code,
        )

    if "validationerror" in name.lower() or "validation error" in message:
        return ProviderError("schema_validation_failed", "Provider output failed schema validation.")
    if "jsondecodeerror" in name.lower() or "outputparser" in name.lower() or "parsing" in name.lower():
        return ProviderError("malformed_response", "Provider returned malformed structured output.")
    if (
        status_code == 401
        or status_code == 403
        or "authentication" in name.lower()
        or "permissiondenied" in name.lower()
    ):
        return ProviderError("authentication_failed", "Provider rejected the configured credentials.", status_code=status_code)
    if status_code == 429 or "ratelimit" in name.lower() or "rate limit" in message:
        return ProviderError("rate_limited", "Provider rate limit was reached.", transient=True, status_code=status_code)
    if (
        status_code == 404
        or "notfound" in name.lower()
        or "model_not_found" in message
        or "does not exist" in message
        or "decommission" in message
        or "model not found" in message
    ):
        return ProviderError("model_unavailable", "Configured model is unavailable.", status_code=status_code)
    if (
        status_code in {408, 504}
        or "timeout" in name.lower()
        or "timed out" in message
        or isinstance(exc, TimeoutError)
    ):
        return ProviderError("timeout", "Provider request timed out.", transient=True, status_code=status_code)
    if (
        "connection" in name.lower()
        or "network" in name.lower()
        or isinstance(exc, ConnectionError)
    ):
        return ProviderError("network_error", "Provider network request failed.", transient=True)
    if status_code is not None and 500 <= int(status_code) < 600:
        return ProviderError("provider_error", "Provider returned a server error.", transient=True, status_code=status_code)

    return ProviderError("provider_error", "Provider call failed.", status_code=status_code)
