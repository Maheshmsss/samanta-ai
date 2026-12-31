# AI Provenance and Transparency

Every report records exactly how it was produced and which parts came from a live model,
a deterministic rule, or a fallback. Provenance fields are first-class API, database, UI,
and export fields.

## Report-level provenance

| Field | Meaning |
|---|---|
| `requested_provider` | Provider configured/requested: `groq`, `legacy_llm`, `deterministic`, or `unknown`. |
| `actual_provider` | Provider whose output is actually in the report: `groq`, `legacy_llm`, or `deterministic`. |
| `model_name` | Model id used (e.g. `openai/gpt-oss-120b`) or `deterministic-rules-v1`. |
| `fallback_flag` | `true` whenever requested and actual providers differ because of failure/invalid configuration. |
| `fallback_reason` | Safe machine-readable reason code (see `AI_PROVIDER_AND_GROQ.md`). |
| `analysis_status` | `completed` or `completed_with_fallback`. |
| `provider_latency_ms` | Wall-clock provider call duration in milliseconds when a call was attempted. |
| `token_usage` | Provider-reported `input_tokens`, `output_tokens`, `total_tokens` when available. |
| `ai_mode` | Legacy mode string retained for compatibility (`mock`, `llm`). |
| `confidence` | Always `null` in API responses. Historical databases may contain a value; it is never used in scoring. |

Deterministic mode: `requested_provider="deterministic"`, `actual_provider="deterministic"`,
`fallback_flag=false`, `fallback_reason=null`.

When a provider call fails or is unconfigured: the deterministic result is returned with
`fallback_flag=true`, the safe reason code, and a note prepended to `overall_reasoning`.
The deterministic engine always runs even on successful provider calls, so every report
includes the same twelve checks and coverage figure.

## Check-level provenance

Every report includes twelve entries in `checks`:

```json
{
  "check_id": "deadlines",
  "category": "instruction_clarity",
  "label": "Deadlines",
  "status": "observed",
  "outcome": "barrier",
  "detail": "Deadline wording is present but no explicit calendar date was detected."
}
```

- `status`: `observed` (directly detected), `inferred` (strong signal but not certain),
  `not_assessed` (check could not be applied, e.g. unsupported script or too little text),
  `unable_to_determine`.
- `outcome`: `barrier`, `pass`, or `unavailable`.
- `detail`: human-readable explanation of the rule result.

Coverage is derived only from these check statuses (`assessed` excludes
`not_assessed`/`unable_to_determine` and `unavailable`).

## Finding-level provenance

Each barrier carries:

| Field | Meaning |
|---|---|
| `finding_id` | Stable opaque id used by the improvement assistant. |
| `check_id` | Which of the twelve checks produced the finding (may be null for purely LLM-added findings). |
| `location` | Where the rule applied, e.g. `document-wide` or a section/paragraph hint. |
| `detection_method` | `deterministic_rule` or `llm:groq` / `llm:legacy_llm`. |
| `evidence_strength` | `strong`, `moderate`, or `weak`, set from whether explicit located evidence exists. |
| `assessment_status` | `observed` or `inferred` for findings (not-assessed states do not create findings). |
| `evidence` | Short quote/excerpt supporting the finding. |
| `guideline_references` | Validated Samanta guidance entries (`key`, `title`, `category`, `version`, `guidance_type`, `source`). |
| `recommendation` | Suggested action; guidance is not legal/WCAG certification. |

LLM findings are only accepted if:
- they validate against the strict schema,
- they carry a non-empty evidence quote that appears in the normalised source document
  text (missing or unverified evidence causes the finding to be discarded and the count
  is noted in `overall_reasoning`),
- their guideline keys exist in the seeded guidance and were supplied in the prompt.

Model output cannot set `detection_method`, `assessment_status`, `evidence_strength`,
`finding_id`, or `confidence`; these are overwritten/assigned by Samanta AI.

## Confidence policy

The v0.1 prototype displayed a self-reported LLM confidence. That field:
- is not requested from models,
- does not exist in the strict Groq schema,
- is stripped in the legacy path,
- is stored/returned as `null`,
- never affects deductions or the score.

## Scoring and coverage provenance

Scores are computed only by `scoring_service.evaluate_score` from validated findings and
check coverage. Neither the model nor the prompt can set the score. When coverage is
below 70%, `score` is `null`, `score_label` is `"Limited assessment"`, and the UI/exports
show coverage instead of a numeric score. See `SCORING_METHODOLOGY.md`.

## User-facing transparency

- `frontend/src/components/ProvenancePanel.jsx` shows requested vs actual provider,
  model, fallback flag/reason, status, latency, and token usage.
- `frontend/src/components/CoveragePanel.jsx` shows coverage, assessed/total counts, and
  the per-check table with status/outcome/detail.
- `docs/responsible_ai.md` and the in-app Responsible AI page explain limitations.
- HTML and JSON exports include provenance, coverage, checks, and findings; JSON export
  strips the capability token.

## Observability metadata

LangSmith tracing (when enabled) receives only whitelisted metadata:
`requested_provider`, `actual_provider`, `model_name`, `analysis_status`,
`fallback_flag`, `fallback_reason`, `provider_latency_ms`, `token_usage` (token counts
only), `coverage_percent`, `assessed_checks`, `total_checks`, `finding_count`,
`request_id`, `retrieval_guideline_count`. Inputs and outputs are always empty and
`LANGSMITH_HIDE_INPUTS`/`LANGSMITH_HIDE_OUTPUTS` are forced to `true`. No document text,
prompts, model output, filenames, evidence, or capability tokens are sent.
