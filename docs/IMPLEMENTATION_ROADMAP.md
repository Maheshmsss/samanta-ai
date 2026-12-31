# Implementation Roadmap

This roadmap records what was completed in the six-phase platform evolution and what
remains intentionally out of scope or blocked on approval.

Status legend: **Done** (implemented and verified locally), **Not run** (implemented but
not exercised here), **Blocked** (requires explicit approval, credentials, or cloud spend).

## Phase 0 — Baseline and safeguards (Done)

- Verified clean baseline on `main` at commit `c696e4a`.
- Recorded baseline measurements: 33 backend tests passing, frontend build succeeding,
  one pre-existing lint warning.
- Created feature branch `feature/complete-samanta-ai-platform`; preserved `main` and
  `phase-0-baseline`. No pushes, merges, deployments, or paid resources.
- Installed isolated test dependencies and verified versions of PyMuPDF, `langchain-groq`,
  `langsmith`, and Alembic.

## Phase 1 — Backend foundations (Done)

- SQLAlchemy models extended for provider provenance, coverage/checks, finding metadata,
  guideline versioning, and capability-token hash/expiry.
- Alembic introduced with `0001_baseline` (matching the legacy schema) and
  `0002_provenance_coverage_retention`; fresh upgrades and legacy database stamping are
  covered in tests.
- Settings expanded for Groq, legacy provider, observability, upload limits, timeouts,
  retention, and rate limiting; `.env.example` updated.
- Pydantic schemas extended while preserving backwards-compatible fields.

## Phase 2 — AI, scoring, RAG, privacy, security (Done)

- Deterministic engine expanded to twelve registered checks with statuses, evidence
  strength, locations, and validated citations.
- Provider abstraction with Groq primary (`langchain-groq`, model
  `openai/gpt-oss-120b`, strict JSON-schema structured output), legacy adapter, and
  deterministic fallback with safe reason codes.
- Evidence verification: LLM findings whose quoted evidence is absent from the document
  are discarded; guideline references validated; model confidence ignored.
- Coverage-gated deterministic scoring (`SCORING_METHODOLOGY.md`).
- Versioned guidance knowledge base seeded idempotently; retrieval evaluated against BM25
  before deciding not to add BM25/vector retrieval.
- Capability-token access control, 24h retention with purge loop, explicit deletion.
- PDF hardening (signature check, encryption rejection, page limit, bounded chunked
  uploads, processing timeout), rate limiting, structured JSON logging, privacy-safe
  LangSmith tracing, in-process metrics, error handling without internal leakage.
- Backend test suite expanded to **100 passing tests** (including cross-report
  authorization, log/token hygiene, provider error hygiene, and deadline regression).

## Phase 3 — Frontend platform (Done)

- Refresh-safe `/report/:analysisId` routes; legacy `/results` redirect.
- Local report history with capability tokens stored locally and expiry pruning.
- Report view with provenance, coverage, checks, barriers, missing information,
  suggestions, improvement assistant, delete, HTML/JSON export, print.
- Accessible interactions (labels, alerts, status regions, keyboard focus, skip link,
  reduced motion, print styles).
- Component/unit tests: **29 passing**; lint clean; production build succeeds;
  `npm audit` reports **0 vulnerabilities** after a compatible `npm audit fix`.
- Playwright E2E covering analyze → report → refresh → improve → JSON/HTML export →
  history → delete, plus direct-link, legacy-redirect, and invalid-upload cases, with
  token/secrets assertions on storage, DOM, console, network, exports and API responses:
  **4 passing**.
- Automated accessibility E2E coverage for semantic landmarks/headings/names, skip-link
  and keyboard focus order/visibility, alert and dialog semantics, computed color
  contrast, and mobile/tablet/desktop overflow: **5 passing** (9 total). Manual
  screen-reader, human keyboard, cross-browser, and zoom/reflow checks remain
  **NEEDS MANUAL VERIFICATION**.

## Phase 4 — Deployment and CI (Done; runtime builds Not run)

- Production backend Dockerfile (non-root user, healthcheck, repo-root build context,
  `/data` volume for SQLite).
- Production frontend Dockerfile (Vite build → unprivileged nginx, SPA fallback and
  security headers in `frontend/nginx.conf`).
- `docker-compose.yml` updated to the production-style stack.
- Azure Static Web Apps config in `frontend/public/staticwebapp.config.json`; the
  pre-existing `azure-static-web-apps-*.yml` workflow was left untouched.
- GitHub Actions CI (`.github/workflows/ci.yml`): backend migration check + tests,
  frontend lint/test/build, Playwright E2E job.
- **Not run:** `docker build` / `docker compose up` were not executed because the local
  Docker daemon is unavailable in this environment.
- **Blocked:** Azure deployment, cloud resources, live LangSmith calls, and Docker
  runtime verification. The live Groq golden-case evaluation was completed during final
  verification (see `TESTING_AND_EVALUATION.md`).

## Phase 5 — Evaluation harness (Done)

- `evaluation/golden_cases.json`: version 2.0 with 17 synthetic cases (demo documents
  plus targeted fixtures for missing information, ambiguity, plain-language controls,
  unsupported claims, prompt injection, and an Arabic advisory), covering 197 labelled
  checks with explicit expected barrier/pass/unavailable outcomes.
- `evaluation/evaluate.py`: offline deterministic evaluation with
  scoring/coverage/guidance invariants, plus curated-key vs category-metadata vs BM25
  retrieval comparison. Expansion exposed and fixed an informational-date deadline
  false positive.
- `evaluation/evaluate_live.py`: isolated synthetic-only live Groq evaluation measuring
  category precision/recall/F1, independent evidence validity, provenance, consistency,
  prompt-injection resistance, and key/system-prompt leakage. Measured on 15 cases:
  precision 0.6977, recall 0.8571, F1 0.7692, accepted evidence 52/52 valid, no
  fallbacks, and low repeat consistency (mean Jaccard 0.5833); limitations documented.
- Measured results saved in `evaluation/results/latest.json`, `summary.md`,
  `live_groq_latest.json`, and `live_groq_summary.md`.
- Decision: keep curated key mapping + category metadata; do not add BM25/vector
  retrieval.

## Phase 6 — Documentation (Done)

Required documents: `PROJECT_ARCHITECTURE.md`, `IMPLEMENTATION_ROADMAP.md`,
`AI_PROVIDER_AND_GROQ.md`, `AI_PROVENANCE.md`, `SECURITY_AND_PRIVACY.md`,
`SCORING_METHODOLOGY.md`, `RAG_AND_GUIDELINES.md`, `TESTING_AND_EVALUATION.md`,
`DEPLOYMENT.md`, `DECISIONS.md`, `OPERATIONS_RUNBOOK.md`, and an updated `README.md`.
Stale `docs/architecture.md`, `docs/api.md`, and `docs/responsible_ai.md` were rewritten
to match the current implementation.

## Remaining work / next steps

1. Run Docker image builds and `docker compose up` on a machine with a Docker daemon;
   smoke-test `/api/health`, `/api/ready`, persistence, non-root execution, secret
   exclusion, and the SPA deep link.
2. Provision Azure Static Web Apps and the backend container with explicit owner approval,
   configure secrets (`GROQ_API_KEY`, optional LangSmith key), and point
   `VITE_API_BASE_URL`/`CORS_ORIGINS` at the deployed origins.
3. Perform manual accessibility verification with real screen readers, keyboard-only
   users, cross-browser and zoom/reflow settings, and diverse users.
4. Improve live LLM precision/consistency (0.6977 precision, 0.5833 mean repeat Jaccard)
   before relying on LLM findings beyond advisory leads.
5. Decide whether/when to replace SQLite with a server database if the backend scales
   beyond a single instance (see `SECURITY_AND_PRIVACY.md` and `DECISIONS.md`).
6. Expand the golden dataset with independent reviewer labels and real-world,
   appropriately consented documents before treating any metric as a general accuracy
   claim; live LangSmith tracing remains unrun pending an acceptable key/scope.
