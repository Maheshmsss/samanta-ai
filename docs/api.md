# API Reference

Base URL locally: `http://localhost:8000`. Interactive OpenAPI docs are available at
`/docs`. All endpoints are under `/api`.

## Authentication model

- `POST /api/analyze` is anonymous (rate limited).
- Report read, delete, and improvement require the capability token returned **only**
  in the analysis creation response, sent as:

  ```
  X-Report-Token: <capability_token>
  ```

- Missing, wrong, unknown, or expired tokens return `404`
  `{"detail": "Analysis not found or access denied."}`. There is no public listing
  endpoint.

## Common headers and errors

Responses include `X-Request-ID` (echoed if supplied and matching
`^[A-Za-z0-9._-]{1,64}$`), `X-Content-Type-Options: nosniff`,
`Referrer-Policy: no-referrer`, and `Cache-Control: no-store` on `/api/analysis*`.

| Status | Meaning |
|---|---|
| `400` | Invalid input: missing text/file, unsupported file type, corrupt/encrypted/empty PDF, too little text (<5 words), unknown finding. |
| `404` | Report/finding not found, missing/wrong/expired token. |
| `408` | PDF extraction timed out. |
| `413` | Upload exceeds `MAX_UPLOAD_SIZE_MB` or text exceeds `MAX_TEXT_LENGTH`. |
| `422` | Request validation error (FastAPI/Pydantic). |
| `429` | Rate limit exceeded; response includes `Retry-After`. |
| `500` | Unexpected error (generic message; correlate with `X-Request-ID` in logs). |
| `503` | `/api/ready` database unavailable. |
| `504` | Analysis processing timed out. |

## Endpoints

### `POST /api/analyze`

Content type `multipart/form-data`. Provide exactly one of:

| Field | Type | Notes |
|---|---|---|
| `file` | file | `.pdf` only; signature, encryption, size and page checks apply. |
| `text` | string | Pasted text, max `MAX_TEXT_LENGTH` characters, at least 5 words. |

Rate limit: `RATE_LIMIT_ANALYZE_PER_MINUTE` per client host when enabled.

`200` response (`AnalysisResponse`):

```json
{
  "analysis_id": "uuid",
  "filename": null,
  "input_type": "text",
  "score": 40,
  "score_label": "Needs Improvement",
  "summary": "...",
  "overall_reasoning": "...",
  "confidence": null,
  "ai_mode": "mock",
  "barriers": [
    {
      "finding_id": "f_...",
      "check_id": "language_clarity",
      "category": "language_accessibility",
      "severity": "medium",
      "title": "...",
      "description": "...",
      "evidence": "...",
      "recommendation": "...",
      "location": "document-wide",
      "detection_method": "deterministic_rule",
      "evidence_strength": "moderate",
      "assessment_status": "observed",
      "guideline_references": [
        {
          "key": "gl-002",
          "title": "Avoid unexplained jargon and legal phrasing",
          "category": "language_accessibility",
          "version": 1,
          "guidance_type": "samanta_guidance",
          "source": null
        }
      ]
    }
  ],
  "missing_information": ["..."],
  "simplification_suggestions": [{"original": "...", "simplified": "..."}],
  "extracted_text_preview": "...",
  "created_at": "2026-12-31T12:00:00Z",
  "requested_provider": "groq",
  "actual_provider": "deterministic",
  "model_name": "deterministic-rules-v1",
  "fallback_flag": true,
  "fallback_reason": "missing_credentials",
  "analysis_status": "completed_with_fallback",
  "provider_latency_ms": 3,
  "token_usage": null,
  "coverage_percent": 100.0,
  "assessed_checks": 12,
  "total_checks": 12,
  "coverage_status": "complete",
  "checks": [
    {
      "check_id": "readability_complexity",
      "category": "readability",
      "label": "Readability complexity",
      "status": "observed",
      "outcome": "barrier",
      "detail": "..."
    }
  ],
  "capability_token": "returned-once-secret",
  "expires_at": "2027-01-01T12:00:00Z"
}
```

Notes:
- `score` is `null` and `score_label` is `"Limited assessment"` when
  `coverage_percent < 70`.
- `coverage_status`: `limited` (<70), `partial` (70–<100), `complete` (100).
- `capability_token` is present only on creation and never returned on GET/delete or in
  exports. Store it client-side and send it in `X-Report-Token`.
- `confidence` is always `null`.
- `fallback_reason` is one of: `missing_credentials`, `authentication_failed`,
  `rate_limited`, `timeout`, `network_error`, `model_unavailable`,
  `malformed_response`, `schema_validation_failed`,
  `invalid_provider_configuration`, `provider_error`.

### `GET /api/analysis/{analysis_id}`

Requires `X-Report-Token`. Returns the same shape as above with
`capability_token: null`. `404` if unknown, token mismatch, or expired (expired rows are
deleted on access).

### `DELETE /api/analysis/{analysis_id}`

Requires `X-Report-Token`. Deletes the report and barriers immediately.

`200` response:

```json
{"deleted": true, "analysis_id": "uuid"}
```

### `POST /api/analysis/{analysis_id}/improve`

Requires `X-Report-Token`. Body:

```json
{"finding_id": "f_..."}
```

`200` response (`ImprovementResponse`):

```json
{
  "finding_id": "f_...",
  "original_text": "extracted excerpt or first sentence context",
  "improved_text": "suggested revision (original document is unchanged)",
  "changes": ["Replaced 'shall' with 'must'"],
  "preserved_facts": ["15 August 2026", "Rs. 500"],
  "fact_preservation_verified": true,
  "requires_human_review": false,
  "message": "All detected facts from the excerpt are preserved. ..."
}
```

- The stored report is never modified.
- `requires_human_review` is `true` when a fact is missing, a placeholder was added for
  missing information, or no safe automatic rewrite exists.
- Unknown finding or unauthorized report returns `404`.

### `GET /api/health`

```json
{
  "status": "ok",
  "ai_provider": "groq",
  "requested_provider": "groq",
  "demo_mode": false
}
```

### `GET /api/ready`

Checks DB connectivity (`SELECT 1`) and whether the requested provider appears
configured. Returns `503` with the same JSON shape when DB is unavailable.

```json
{
  "status": "ready",
  "database": "ok",
  "requested_provider": "groq",
  "provider_configured": true,
  "model_name": "openai/gpt-oss-120b"
}
```

### `GET /api/guidelines`

Returns the twelve seeded, versioned Samanta guidance entries:

```json
[
  {
    "id": "...",
    "key": "gl-001",
    "category": "language_accessibility",
    "title": "Offer regional-language versions",
    "content": "...",
    "source": null,
    "version": 1,
    "guidance_type": "samanta_guidance"
  }
]
```

### `GET /api/metrics`

In-process counters and latency averages since process start. No document content.

```json
{
  "service": "samanta-ai",
  "metrics": {
    "counters": {"http_requests_total": 12, "analysis_total": 2},
    "latency": {"http_request": {"count": 12, "avg_ms": 14.2}}
  }
}
```

### `GET /`

Returns basic service pointers (`/docs`, `/api/health`, `/api/ready`).
