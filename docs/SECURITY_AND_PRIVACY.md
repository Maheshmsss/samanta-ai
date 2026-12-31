# Security and Privacy

Samanta AI processes potentially sensitive public notices and personal submissions. The
design minimises data retention and exposure while keeping the prototype easy to run.

## 1. Report access model

- Anonymous use is supported: no account, email, or login is required.
- On analysis creation the backend generates a high-entropy capability token
  (`secrets.token_urlsafe(32)`, 256 bits). Only its SHA-256 hash is stored in SQLite.
  The plaintext token is returned once in the creation response and never persisted or
  logged server-side.
- All read, delete, and improvement endpoints require the header `X-Report-Token`.
  Verification uses `hmac.compare_digest` over the SHA-256 hash and also checks
  `expires_at`.
- Unauthorized, unknown, or expired reports all return the same `404` response
  (`Analysis not found or access denied.`) to avoid leaking existence. Expired rows are
  opportunistically deleted on access.
- There is **no public listing** endpoint. There is no way to enumerate or browse reports.
- `GET /api/analysis/{id}` and `DELETE /api/analysis/{id}` set `Cache-Control: no-store`
  (middleware sets it on all `/api/analysis` paths).
- The frontend stores tokens and report summaries in `localStorage` (key
  `samanta.reportHistory.v1`), never in URLs. Exported JSON strips `capability_token`;
  exported HTML omits it. A direct link in a browser without the local token shows a
  "Report not available" state.

Limitations: anyone with both the report URL and the browser-local token can read the
report; localStorage is origin-scoped and accessible to scripts on that origin. Users on
shared devices should delete saved reports or clear browser storage.

## 2. Retention and deletion

- Default retention: `REPORT_TTL_HOURS=24`. `expires_at` is stored with each analysis.
- Explicit deletion: `DELETE /api/analysis/{analysis_id}` with capability header removes
  the report and cascaded barriers immediately.
- Automatic purge: a background task runs every `CLEANUP_INTERVAL_SECONDS` (default
  3600s, minimum 10s) and also at startup, deleting expired analyses and cascaded
  barriers.
- Frontend history prunes entries whose `expires_at` has passed and caps stored entries
  at 25; deletion removes the local entry as well as the server row.

## 3. Upload and input hardening

- Only `.pdf` uploads are accepted; filename is sanitised to `[A-Za-z0-9._\- ]` and
  truncated to 200 characters.
- Uploads are read in 64 KiB chunks and aborted with `413` as soon as
  `MAX_UPLOAD_SIZE_MB` (default 10 MB) is exceeded.
- PDF handling (`pdf_service.py`): requires `%PDF-` signature in the first 1024 bytes,
  rejects password-protected/encrypted files, rejects empty/corrupt/unreadable files,
  enforces `MAX_PDF_PAGES` (default 50), and rejects PDFs with no extractable text.
- Extracted text is limited to `MAX_TEXT_LENGTH` (default 100,000 characters); pasted
  text is bounded the same way and must contain at least 5 words.
- PDF extraction and provider analysis run off the event loop with timeouts
  (`PDF_PROCESSING_TIMEOUT_SECONDS=30`, `AI_PROCESSING_TIMEOUT_SECONDS=120`), returning
  `408`/`504` instead of hanging.
- Extracted text is stored in the database to support later improvement suggestions and
  is removed with the report on deletion or expiry. Only a 600-character preview is
  returned by the API.

## 4. Rate limiting

- In-process sliding-window limiter keyed by client host:
  - analyse: `RATE_LIMIT_ANALYZE_PER_MINUTE` (default 10/min)
  - general API: `RATE_LIMIT_GENERAL_PER_MINUTE` (default 120/min)
  - `/api/health`, `/api/ready`, `/api/metrics` are exempt.
- Disabled in tests via `RATE_LIMIT_ENABLED=false`.
- Limitation: in-memory and per-process. Multiple replicas each have their own counters;
  production should add a shared limiter or gateway rate limit if scaled out.

## 5. Secrets and logs

- No secrets are hard-coded. Configuration comes from environment variables / local
  `.env` (git-ignored). `backend/.env.example` documents values without secrets.
- Structured JSON logs include timestamp, level, logger, message, request id, method,
  path, status code, and duration. Request bodies, document text, prompts, evidence,
  capability tokens, and API keys are never logged.
- Error responses return generic messages; unexpected exceptions return
  `{"detail": "An unexpected error occurred. Please try again.", "request_id": ...}`.
- `X-Request-ID` is accepted only if it matches `^[A-Za-z0-9._-]{1,64}$`; otherwise a new
  random id is generated and echoed on responses.
- Security headers: `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`
  on API responses. Frontend nginx/SWA config adds `X-Frame-Options: DENY`,
  `Referrer-Policy`, `Permissions-Policy`, and a restrictive `Content-Security-Policy`.
- CORS is restricted to `CORS_ORIGINS` (comma-separated) and allows methods
  `GET, POST, DELETE, OPTIONS` with headers `Content-Type, X-Report-Token, X-Request-ID`.

## 6. AI provider privacy

- When `AI_PROVIDER=groq` (or `llm`), document text is sent to that third-party provider
  to produce findings. Operators must disclose this to users and review provider data
  terms before production use. Deterministic mode sends nothing externally.
- LLM output is untrusted input: strict schema validation, mandatory non-empty evidence
  quotes verified against source text (findings without them are discarded), guideline
  key whitelisting, and deterministic scoring prevent model output from setting scores,
  provenance, or unsupported citations.
- Prompts mark retrieved guidance as trusted and document text as data to analyse
  (prompt-injection mitigation), though no prompt-injection guarantee is claimed.

## 7. Observability privacy

- LangSmith tracing is off by default (`LANGSMITH_TRACING=false`) and requires
  `LANGSMITH_API_KEY`.
- When enabled, `LANGSMITH_HIDE_INPUTS=true` and `LANGSMITH_HIDE_OUTPUTS=true` (plus
  `LANGCHAIN_*` aliases) are forced in code before any client initialisation.
- Traces are created with empty `inputs={}` and `outputs={}` and whitelisted metadata only
  (see `AI_PROVENANCE.md`). Document text, prompts, model text, filenames, evidence, and
  capability tokens are excluded. Tracing failure never breaks analysis.

## 8. Operational endpoints

- `GET /api/health` — liveness, no secrets.
- `GET /api/ready` — database `SELECT 1` and whether the requested provider appears
  configured (boolean only); returns `503` when the DB is unavailable.
- `GET /api/metrics` — in-process counters and latency averages, no document content.
  It is unauthenticated; restrict at the ingress/gateway in production if needed.

## 9. Improvement assistant safety

- Rewrites a selected excerpt only; the stored report/document is never modified.
- Extracts and verifies dates, times, numbers, currency, emails, URLs, and phone numbers;
  if any are missing from the suggestion, `fact_preservation_verified=false` and human
  review is required with the missing facts listed.
- Missing-information findings receive a clearly marked placeholder, not invented facts,
  and are flagged for human review.
- When no safe rewrite exists, the original text is returned with a manual-review flag.
- The frontend labels suggestions as requiring human review and presents the
  fact-preservation result; suggestions are not applied automatically.

## 10. Reporting a vulnerability

Do not open a public issue with exploit details. Contact the repository owner privately
with reproduction steps. No production environment is currently deployed as part of
this repository state.
