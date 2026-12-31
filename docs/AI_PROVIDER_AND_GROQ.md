# AI Provider and Groq Integration

Samanta AI supports three analysis modes selected by `AI_PROVIDER`:

| `AI_PROVIDER` | Provider | Network call | Notes |
|---|---|---|---|
| `groq` (default) | Groq via `langchain-groq` `ChatGroq` | Yes, when key configured | Primary provider. Missing key or any failure falls back to deterministic with a recorded reason. |
| `deterministic` (alias: `mock`) | Built-in rule engine | No | Offline 12-check analysis. Used in tests, evaluation, and as fallback. |
| `llm` | Legacy OpenAI-compatible Chat Completions adapter | Yes, when key configured | Retained for backwards compatibility only. |

## Model and configuration

Default Groq model: `GROQ_MODEL=openai/gpt-oss-120b`.

Official Groq documentation was checked on 2026-12-31 and confirmed that
`openai/gpt-oss-120b` is a current model and supports strict structured outputs, and that
`langchain-groq` is the current Python integration package. Installed versions in this
project: `langchain-groq==1.2.1` (`groq==1.7.0`, `langchain-core==1.9.8`).

Local configuration is loaded from `backend/.env` (resolved relative to the backend
package, so the working directory does not matter). Process environment variables take
precedence over `.env`. See `backend/.env.example`:

| Variable | Default | Purpose |
|---|---|---|
| `AI_PROVIDER` | `groq` | Selects provider. |
| `GROQ_API_KEY` | empty | Groq API key. Never commit. |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Groq model id. |
| `GROQ_TIMEOUT_SECONDS` | `30` | Client timeout. |
| `GROQ_MAX_RETRIES` | `2` | SDK retry count (passed to `ChatGroq`). |
| `GROQ_MAX_TOKENS` | `8192` | Max completion tokens. `gpt-oss` spends tokens on reasoning before emitting strict JSON; 2048 can truncate output and trigger `json_validate_failed`. |
| `LLM_API_KEY`, `LLM_API_BASE_URL`, `LLM_MODEL`, `LLM_TIMEOUT_SECONDS` | — | Legacy adapter only. |

## Call contract

`GroqProvider` constructs:

```python
ChatGroq(
    model=settings.GROQ_MODEL.strip(),
    api_key=settings.GROQ_API_KEY.strip(),
    temperature=0,
    timeout=settings.GROQ_TIMEOUT_SECONDS,
    max_retries=max(0, settings.GROQ_MAX_RETRIES),
    max_tokens=settings.GROQ_MAX_TOKENS,
).with_structured_output(
    LLMAnalysisOutput,
    method="json_schema",
    include_raw=True,
    strict=True,
)
```

`LLMAnalysisOutput` (in `backend/app/ai/schemas.py`) is a strict Pydantic schema that
covers summary, barriers (category, severity, title, description, optional evidence and
recommendation, guideline keys), missing information, simplification suggestions, and
overall reasoning. It deliberately excludes `confidence`, provenance, assessment status,
severity deduction weights, and finding IDs — those are assigned by Samanta AI, never by
the model. A test verifies that the bound schema exposed to Groq has no `confidence`
property.

Prompts (`ai/prompts.py`) place the versioned guidance block first with an instruction
that guidance is trusted and document text is untrusted data. The document text is
delimited as analysis input. Only the analysis contract is requested; no legal or WCAG
certification is claimed.

## Response processing

1. Provider output is parsed and validated into `LLMAnalysisOutput`.
2. Findings are merged with deterministic findings:
   - Deterministic barriers are always retained.
   - LLM findings with no quoted evidence, or whose evidence is not found in the source
     document text, are discarded (the prompt requests an exact non-empty quote for every
     barrier) and the count is recorded in the reasoning text.
   - Finding metadata is assigned by `ai_service`: `detection_method="llm:<provider>"`,
     `assessment_status="inferred"`, `evidence_strength` based on whether located
     evidence exists, generated `finding_id`.
   - Guideline reference keys are filtered to those that exist in the seeded knowledge
     base and were provided in the prompt guidance context.
   - `confidence` is forced to `None`.
3. Deterministic checks always run, regardless of provider, and determine coverage.

## Safe fallback reasons

Provider failures never propagate raw exceptions or document content. `ai/errors.py`
classifies failures into stable codes stored in `fallback_reason`:

`missing_credentials`, `authentication_failed`, `rate_limited`, `timeout`,
`network_error`, `model_unavailable`, `malformed_response`,
`schema_validation_failed`, `invalid_provider_configuration`, `provider_error`.
Groq HTTP 400 structured-output failures such as `json_validate_failed` (including
output truncated at `GROQ_MAX_TOKENS`) are classified as `schema_validation_failed`
without recording provider payloads.

When fallback occurs:

- `requested_provider` = what was configured
- `actual_provider` = `deterministic`
- `model_name` = `deterministic-rules-v1`
- `fallback_flag` = `true`
- `fallback_reason` = safe code
- `analysis_status` = `completed_with_fallback`

The report UI, exported HTML/JSON, and API expose these fields so a fallback is never
presented as a live model result.

## What the provider may and may not do

Allowed:
- Add descriptive/semantic findings in addition to deterministic checks.
- Supply evidence quotes, descriptions, recommendations, and suggestion rewrites.
- Reference only guidance keys supplied in the prompt.

Not allowed / ignored:
- Setting the accessibility score (scoring is always deterministic Python).
- Setting coverage/check assessment status.
- Supplying model confidence to influence deductions (field not in schema; ignored).
- Certifying legal compliance or WCAG conformance.

## Testing and live verification

- `backend/tests/test_providers.py` mocks the Groq structured runnable and asserts the
  strict schema binding, mapping of output, omission of model-controlled metadata,
  truncation/structured-output error classification, and privacy-safe tracing.
- `backend/tests/test_ai_fallback.py` and `test_ai_service.py` verify fallback
  provenance for missing credentials, malformed output, and error classification.
- A controlled single-document live smoke test was run against the real Groq API using
  the locally configured key (never printed or stored in the repository). It initially
  exposed that `GROQ_MAX_TOKENS=2048` truncated `gpt-oss` reasoning + strict JSON
  (`json_validate_failed`); after raising the default to `8192`, the same call succeeded
  with `actual_provider=groq`, `model=openai/gpt-oss-120b`, `fallback_flag=False`, and no
  schema errors (~4.5s, 3207 total tokens). Details are in `TESTING_AND_EVALUATION.md`.
- A live evaluation across the 15 scorable synthetic golden cases was also run with
  `evaluation/evaluate_live.py` (isolated DB, no raw content or key stored): LLM category
  precision 0.6977, recall 0.8571, F1 0.7692, accepted evidence validity 52/52, zero
  fallbacks, prompt-injection/leak checks passed, and repeat consistency mean Jaccard
  0.5833. Results and limitations are in `TESTING_AND_EVALUATION.md` and
  `evaluation/results/live_groq_summary.md`; these small synthetic results are not a
  general quality guarantee.
