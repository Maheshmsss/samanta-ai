# Operations Runbook

Operational guide for running and troubleshooting Samanta AI. No production deployment
exists yet; this runbook applies to local/container runs and future Azure deployment.

## 1. Health and readiness

| Endpoint | Purpose | Expected |
|---|---|---|
| `GET /api/health` | Liveness | `200` `{"status":"ok","ai_provider":...,"requested_provider":...,"demo_mode":...}` |
| `GET /api/ready` | Readiness (DB `SELECT 1`) | `200` `{"status":"ready","database":"ok","requested_provider":...,"provider_configured":bool,"model_name":...}`; `503` if DB fails |
| `GET /api/metrics` | In-process counters and latency averages | `200` `{"service":"samanta-ai","metrics":{"counters":{...},"latency":{...}}}` |
| `GET /api/guidelines` | Seeded guidance entries | `200` list of 12 versioned entries |

`provider_configured=false` with `requested_provider=groq` means `GROQ_API_KEY` is
missing: analyses will still work via deterministic fallback with reason
`missing_credentials`. Check `/api/health` `demo_mode` and the report's `fallback_flag`.

## 2. Logs and metrics

- Logs are single-line JSON on stdout/stderr:
  `timestamp`, `level`, `logger`, `message`, plus request fields
  (`request_id`, `method`, `path`, `status_code`, `duration_ms`) where relevant.
- Every response includes `X-Request-ID` (accepted from a valid client header or
  generated). Quote it when correlating an error; 500 responses include it in the body.
- Logs never include document text, prompts, tokens, or keys.
- Metrics counters include `http_requests_total`, `analysis_total`,
  `analysis_deterministic_total`, `analysis_llm_total`, `analysis_fallbacks_total`,
  `analysis_deleted_total`, `rate_limited_total`, plus latency snapshots
  (`http_request`, `provider_<name>`). Metrics are per-process and reset on restart.

## 3. Common operational scenarios

### 3.1 Analyses unexpectedly show deterministic provider / fallback

1. Check `/api/ready`: `requested_provider`, `provider_configured`, `model_name`.
2. If `provider_configured=false`, set `GROQ_API_KEY` (secret) and restart/refresh the
   service. The key is read at startup via cached settings.
3. If configured, inspect the report's `fallback_reason` code:
   - `authentication_failed` — invalid/revoked key.
   - `rate_limited` — Groq 429; wait/retry or increase limits/plan.
   - `timeout` / `network_error` — connectivity or `GROQ_TIMEOUT_SECONDS` too low.
   - `model_unavailable` — `GROQ_MODEL` retired/incorrect id.
   - `malformed_response` / `schema_validation_failed` — provider returned output not
     matching the strict schema; check `GROQ_MODEL` supports strict structured output
     and review logs by request id (no content is logged).
   - `missing_credentials` — empty key.
   - `invalid_provider_configuration` — unknown `AI_PROVIDER` or empty model.
4. Remember fallback is by design: analysis still completes with deterministic results.

### 3.2 Upload rejected

| Status | Meaning / action |
|---|---|
| `400` | Not a PDF extension, invalid/corrupt/password-protected PDF, no extractable text (scanned image), too little text (<5 words), or missing input. |
| `408` | PDF extraction exceeded `PDF_PROCESSING_TIMEOUT_SECONDS`; suggest smaller PDF or pasted text. |
| `413` | Upload exceeds `MAX_UPLOAD_SIZE_MB`, pasted/extracted text exceeds `MAX_TEXT_LENGTH`. |
| `429` | Rate limit hit; honour `Retry-After` header. |
| `504` | Analysis exceeded `AI_PROCESSING_TIMEOUT_SECONDS`. |

### 3.3 Report not found / access denied (404)

`GET/DELETE/improve` return 404 for all of: unknown id, missing/wrong `X-Report-Token`,
expired report. This is intentional. Check:
- browser has history entry `samanta.reportHistory.v1` with matching id/token;
- `expires_at` has not passed (`REPORT_TTL_HOURS`, default 24);
- report was explicitly deleted;
- for API clients, header is exactly `X-Report-Token: <token>`.

### 3.4 Database migration / startup failure

Startup runs `init_db()` which:
- creates/stamps legacy databases at baseline `0001_baseline` if tables exist without
  `alembic_version`;
- runs `alembic upgrade head`;
- seeds guidelines;
- purges expired reports.

If startup fails on migrations, inspect logs, back up the SQLite file, and run manually:

```bash
cd backend
alembic current
alembic history
alembic upgrade head
```

For a legacy DB copied from the prototype, do not delete it; the stamping path handles it.
For a fresh DB, `alembic upgrade head` creates all tables.

### 3.5 Expired reports accumulating / disk growth

- Purge loop runs every `CLEANUP_INTERVAL_SECONDS` (min 10s; default 3600) and at
  startup. Expired reports are also deleted on access.
- Verify with SQLite: rows with `expires_at <= now` should disappear after the interval.
- To purge immediately without waiting, restart the service (startup purge) or run a
  one-off Python snippet with `capability_service.purge_expired_analyses(SessionLocal())`.
- SQLite file can be vacuumed during maintenance if needed.

### 3.6 Rate limiting in multi-instance deployments

Current limiter is in-memory per process: `RATE_LIMIT_ANALYZE_PER_MINUTE=10`,
`RATE_LIMIT_GENERAL_PER_MINUTE=120`, keyed by client host. Behind a proxy, ensure
uvicorn `--proxy-headers` (already in container CMD) and trusted forwarded headers are
configured so client IPs are correct. With multiple replicas each has independent limits;
use gateway rate limiting or a shared store before scaling out.

### 3.7 Tracing setup

Set `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY=<secret>`, optionally
`LANGSMITH_PROJECT` and `LANGSMITH_ENDPOINT`, then restart. Verify runs appear in the
project with empty inputs/outputs and metadata only. Tracing failures log a warning and
do not affect analysis. To debug prompts/outputs, do not disable hide flags in
production; do it only in a local environment without sensitive data.

## 4. Backup and data handling

- SQLite database file (`DATABASE_URL`, container `/data/samanta.db`) is the only
  persistent state. Reports expire by default in 24 hours; back up only if retaining
  expired data is intended and permitted.
- Guidelines are re-seeded from the versioned JSON on startup; no backup needed unless
  customised.
- To erase all report data: stop service, delete the SQLite DB (or delete rows), restart
  (migrations recreate schema). Browser-local history must be cleared client-side.
- Never copy `.env` or secrets into tickets/logs/backups.

## 5. Upgrade / release procedure

1. Pull the new code; review `backend/alembic/versions/` and `data/guidelines/`.
2. Run backend tests and frontend lint/test/build (or let CI run on the PR).
3. Build and deploy backend image (migrations apply automatically on startup). Keep the
   `/data` volume.
4. Build and deploy frontend with the correct `VITE_API_BASE_URL`.
5. Verify `/api/health`, `/api/ready`, an analysis in deterministic mode, and (if
   configured) a Groq-mode analysis showing `actual_provider=groq` with no fallback.
6. Rollback: redeploy the previous image tags. Database downgrade is not automated;
   restore the SQLite backup if a migration must be reverted.

## 6. Known limitations to communicate

- English-only checks; unsupported scripts produce a "Limited assessment" with no score.
- 12 rule checks are heuristic and not a legal/WCAG compliance audit.
- Improvement suggestions are conservative and require human review.
- SQLite + in-memory rate limiting assume a single backend replica.
- No production deployment or Docker build/runtime verification has been performed in
  this repository state; Docker builds remain blocked on an unavailable local daemon.
  Live Groq evaluation succeeded on 15 synthetic cases with no fallbacks and verified
  evidence/security checks, but showed modest precision (0.6977) and low repeat
  consistency (mean Jaccard 0.5833); see `TESTING_AND_EVALUATION.md`.
- Automated accessibility checks passed locally; manual screen-reader, cross-browser,
  and zoom/reflow verification is still required. Live LangSmith tracing has not been
  run (tracing stays disabled by default).
