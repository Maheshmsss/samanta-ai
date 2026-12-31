# Architecture and Product Decisions

Format: decision, context, choice, consequences/trade-offs. Dates reflect when the
decision was made during this platform evolution (2026-12-31).

## D-001 Anonymous reports with capability tokens

- **Context:** Users analyze notices without wanting accounts; reports contain document
  text that should not be publicly enumerable.
- **Decision:** No accounts. On creation return a 256-bit `secrets.token_urlsafe(32)`
  capability token; store only its SHA-256 hash plus expiry. Require
  `X-Report-Token` for read/delete/improve; return 404 for missing/wrong/expired tokens.
  No public listing endpoint.
- **Trade-offs:** Losing the browser's localStorage loses access to the report until
  expiry (re-upload needed). localStorage is readable by scripts on the same origin, so
  the frontend CSP is important. Token in a header (not URL) keeps it out of history,
  referrers, and logs.

## D-002 24-hour retention and explicit deletion

- **Context:** Minimise stored sensitive document text.
- **Decision:** Default TTL 24h (`REPORT_TTL_HOURS`), background purge every hour plus at
  startup, opportunistic delete on access of expired rows, explicit delete endpoint, and
  local history pruning with 25-entry cap.
- **Trade-offs:** Reports do not persist long-term; users must export to keep results.
  Long-term storage would need explicit consent and a database policy.

## D-003 SQLite + Alembic initially

- **Context:** Prototype with modest single-instance load; existing deployment used
  SQLite; avoid cloud spend.
- **Decision:** Keep SQLite behind SQLAlchemy; introduce Alembic migrations with a
  baseline revision matching the legacy schema and a second migration for new columns.
  Legacy databases without `alembic_version` are stamped at baseline before upgrading.
- **Trade-offs:** SQLite restricts horizontal scaling and concurrent writes; in-memory
  rate limits are per-process. Moving to a server database is a future step if scaling
  out.

## D-004 Azure Static Web Apps + managed Linux container backend

- **Context:** Existing repo had an SWA workflow; frontend is static SPA; backend needs
  Python runtime and persistent storage.
- **Decision:** SPA on Azure Static Web Apps; backend container (Dockerfile) for a managed
  Linux container service such as Azure Container Apps with a persistent volume for
  SQLite. Documented rather than deployed from here.
- **Trade-offs:** Deploying requires Azure resources and owner approval. Container
  single-replica assumption must be respected while on SQLite.

## D-005 Groq primary with `openai/gpt-oss-120b`

- **Context:** Need a current LLM provider with strict structured output and a current
  Python integration.
- **Decision:** Default provider `groq` via `langchain-groq` `ChatGroq`, model
  `GROQ_MODEL=openai/gpt-oss-120b`, `with_structured_output(..., method="json_schema",
  strict=True)`. Missing key or any provider failure falls back to deterministic analysis
  with recorded provenance. Legacy OpenAI-compatible adapter retained as `AI_PROVIDER=llm`.
- **Trade-offs:** Groq requires an external API key and sends document text to a third
  party; deterministic mode remains available for offline/private analysis. Live provider
  quality/latency was not evaluated here.

## D-006 Deterministic 12-check engine always runs

- **Context:** LLM output is non-deterministic and can hallucinate citations or miss
  objective signals.
- **Decision:** Always run twelve rule checks; LLM findings are additive. LLM evidence
  quotes must appear in the source document or the finding is discarded; guideline keys
  must be supplied and seeded; model confidence ignored; score computed only in Python.
- **Trade-offs:** Some LLM-only semantic findings without quotes are lost; deterministic
  checks are English-only and heuristic, so recall on subtle barriers is limited.

## D-007 Coverage separate from score; "Limited assessment" below 70%

- **Context:** The prototype produced a numeric score even when little could be assessed,
  overstating confidence.
- **Decision:** Report coverage (assessed/12 checks) separately. Below 70% show no score
  and label "Limited assessment". At 70–<100% a numeric score may show but cannot be 100.
  Only observed/inferred findings deduct; worst severity per category counts.
- **Trade-offs:** Very short documents often have no score, which is intentional. Users
  see coverage and per-check status to understand why.

## D-008 English-only analysis; unsupported scripts not assessed

- **Context:** The rule set and readability metrics are English only.
- **Decision:** Detect non-Latin/unsupported scripts; mark all checks
  `not_assessed`/`unavailable`, coverage 0%, no score, explanatory summary/reasoning.
  Instead of guessing on languages the rules cannot handle, report the limitation.
- **Trade-offs:** Users with regional-language notices receive no assessment and must rely
  on the guidance that regional-language versions should be offered. Multilingual
  analysis is future work.

## D-009 Preserve the 12 guidance entries as versioned Samanta guidance

- **Context:** Original prototype cited generally-applicable guidance. Presenting it as a
  legal or WCAG standard would overclaim.
- **Decision:** Keep twelve entries `gl-001`–`gl-012`, add `version: 1` and
  `guidance_type: "samanta_guidance"`, validate keys in code, label citations as Samanta
  guidance in API/UI/exports. No claim of legal/WCAG certification.
- **Trade-offs:** Guidance is not authoritative legal advice; owners should adapt or
  expand entries with domain review.

## D-010 Curated retrieval; no BM25/vector store unless evaluation justifies it

- **Context:** Requirement to add BM25/vector retrieval only if evaluation shows benefit.
- **Decision:** Use validated curated key mapping for deterministic citations and
  category metadata loading for prompt context. Evaluation harness compared with BM25
  top-k; curated mapping scored P=1.0/R=1.0 vs BM25 top-4 P=0.62/R=0.87. Do not add
  BM25/vector retrieval now.
- **Trade-offs:** Revisit if the guidance corpus grows large or a larger independent query
  set shows retrieval benefit. Avoids embeddings dependency and extra data exposure.

## D-011 Privacy-safe LangSmith tracing by default off, metadata only

- **Context:** Need observability without sending document content to a third party.
- **Decision:** Tracing off unless `LANGSMITH_TRACING=true` and key present. Force
  `LANGSMITH_HIDE_INPUTS/OUTPUTS=true` before client init; send empty inputs/outputs and
  whitelisted metadata only; failures never break analysis.
- **Trade-offs:** Trace debugging is limited to metadata; no prompt/response inspection.

## D-012 Deterministic improvement assistant with fact-preservation checks

- **Context:** "Improvement assistant with fact preservation" required; LLM rewriting
  risks changing dates, amounts, and contacts.
- **Decision:** Implement deterministic excerpt rewrite (`improvement_service.py`):
  replace known formal phrases, split long semicolon sentences, append a clearly marked
  placeholder for missing-information findings, extract and verify dates/times/numbers/
  currency/emails/URLs/phones survive unchanged, flag human review whenever preservation
  fails, a placeholder is added, or no safe rewrite exists. Original document/report is
  never modified.
- **Trade-offs:** Rewrites are conservative and phrase-list based; suggestions are
  modest. All suggestions require human review before use.

## D-013 Structured JSON logs, request IDs, safe error messages

- **Decision:** JSON logs with request id/method/path/status/duration only (no bodies,
  tokens, or keys); generic 500 responses with request id; `X-Request-ID` validated before
  echo; security headers on API and frontend.
- **Trade-offs:** Less verbose debugging by default; document content never appears in
  logs.

## D-014 Testing stack and CI gates

- **Decision:** Backend pytest; frontend Vitest + Testing Library; Playwright E2E with
  deterministic backend; GitHub Actions workflow running all three. Added dev
  dependencies and resolved npm audit findings with compatible updates (`npm audit fix`,
  no force). E2E workflow runs on Ubuntu with Playwright Chromium.
- **Trade-offs:** Local equivalents of all CI jobs are verified; remote GitHub Actions
  results apply to the pushed branch/PR and are not embedded in this document. Vitest 5
  and Playwright 1.66 are recent versions; Node 22 is used for frontend CI and images.
- **Accessibility gates:** Playwright includes automated semantics, skip-link/keyboard
  focus, alert/dialog, computed contrast, and responsive-overflow checks. Automated
  checks are not a WCAG conformance claim; manual screen-reader/cross-browser/zoom
  verification remains required.

## D-015 Groq completion budget, mandatory evidence quotes, and fixed `.env` resolution

- **Context:** A live controlled Groq smoke test with `openai/gpt-oss-120b` returned
  HTTP 400 `json_validate_failed`: `GROQ_MAX_TOKENS=2048` was consumed by the model's
  reasoning before it could emit the strict JSON payload, causing fallback every time.
  Loading `backend/.env` also depended on the process working directory.
- **Decision:** Raise `GROQ_MAX_TOKENS` default to `8192`; map Groq structured-output
  failures (`json_validate_failed`, `tool_use_failed`, truncation markers) to
  `schema_validation_failed` without recording payloads; require non-empty verified
  evidence quotes for every LLM finding (missing or unverified quotes are discarded);
  resolve `backend/.env` relative to the backend package while keeping process env
  variables dominant.
- **Trade-offs:** Higher completion budget allows reasoning + strict JSON at the cost of
  larger worst-case token usage; strict evidence verification may drop more LLM findings
  than before, favoring traceability over recall.
