# Project Architecture

Samanta AI is an **inclusion and accessibility gap auditor**: it analyses public and
community-service documents and points out barriers in the *document and service*, not
in the reader. The platform is split into a React/Vite frontend, a FastAPI backend, a
versioned guidance knowledge base, and an offline evaluation harness.

## 1. Runtime topology

```
Browser (React 19 + Vite + Tailwind)
   │  same-origin or VITE_API_BASE_URL
   ▼
FastAPI backend (Python 3.12, uvicorn)
   ├─ request middleware: request ID, security headers, rate limiting, structured logs
   ├─ /api/analyze ──► PDF extraction (PyMuPDF) or text cleaning
   │                    ──► deterministic 12-check engine (always runs)
   │                    ──► optional LLM provider (Groq / legacy OpenAI-compatible)
   │                    ──► evidence verification + guideline validation
   │                    ──► coverage-gated scoring (plain Python)
   │                    ──► persist Analysis + Barriers, issue capability token
   ├─ /api/analysis/{id} ──► capability-token authorised read
   ├─ /api/analysis/{id}/improve ──► deterministic fact-preserving excerpt suggestion
   ├─ /api/analysis/{id} DELETE ──► explicit deletion
   ├─ /api/health, /api/ready, /api/metrics, /api/guidelines
   ▼
SQLite (SQLAlchemy + Alembic migrations)
   ├─ analyses, barriers, guidelines
   └─ capability token hash + expiry; 24h default retention
```

Deployment targets (documented in `DEPLOYMENT.md`): Azure Static Web Apps for the
frontend and a managed Linux container for the backend. Locally, `docker compose` runs the
same production images or the services can be started directly for development.

## 2. Backend modules

| Path | Responsibility |
|---|---|
| `backend/app/main.py` | App factory, lifespan (migrate DB, seed guidelines, purge expired reports, cleanup loop), request middleware, CORS, error handlers. |
| `backend/app/api/routes.py` | HTTP contract, upload limits, capability authorisation, timeouts, rate limiting. |
| `backend/app/services/pdf_service.py` | PDF signature check, encryption/password rejection, page limit, text extraction/cleaning. |
| `backend/app/services/nlp_service.py` | Deterministic readability, structure, formality, and accessibility signal extraction. |
| `backend/app/ai/deterministic.py` | Twelve registered checks, deterministic findings, guideline mapping, unsupported-script handling. |
| `backend/app/ai/groq_provider.py` | Primary Groq integration via `langchain-groq` `ChatGroq` with strict JSON-schema structured output. |
| `backend/app/ai/legacy_provider.py` | Retained OpenAI-compatible Chat Completions adapter (`AI_PROVIDER=llm`). |
| `backend/app/ai/prompts.py`, `schemas.py`, `errors.py`, `base.py` | Prompt construction, strict model output schema, safe typed error codes, provider contract. |
| `backend/app/services/ai_service.py` | Orchestrates deterministic checks + provider, fallback, evidence verification, guideline validation, provenance, observability. |
| `backend/app/services/rag_service.py` | Seeds and validates the 12 versioned guidance entries; category/key retrieval; no vector store. |
| `backend/app/services/scoring_service.py` | Coverage-gated deterministic score; LLM output never sets a score. |
| `backend/app/services/improvement_service.py` | Fact-preserving excerpt rewrite with verification and human-review flags. |
| `backend/app/services/capability_service.py` | 256-bit URL-safe capability token, SHA-256 hash storage, constant-time verification, expiry, purge. |
| `backend/app/services/observability.py` | Privacy-safe LangSmith tracing (inputs/outputs always hidden, whitelisted metadata only). |
| `backend/app/services/rate_limit.py`, `metrics.py`, `logging_config.py` | In-memory sliding-window limiter, counters, JSON logs. |
| `backend/app/models/analysis.py` | SQLAlchemy models: `Analysis`, `Barrier`, `Guideline`. |
| `backend/app/schemas/analysis.py` | Pydantic request/response and provider-output contracts. |
| `backend/alembic/` | Migrations: `0001_baseline`, `0002_provenance_coverage_retention`. |

## 3. Analysis pipeline

1. **Input** — pasted text or PDF (validated extension, `%PDF-` signature, size limit,
   page limit, no encryption), extracted/cleaned with line/paragraph structure preserved.
2. **Deterministic checks** — all twelve checks always run. Each check reports a status
   (`observed`, `inferred`, `not_assessed`, `unable_to_determine`) and an outcome
   (`barrier`, `pass`, `unavailable`). Unsupported scripts (non-Latin) mark every check
   `not_assessed`/`unavailable` and produce no score.
3. **Provider (optional)** — if `AI_PROVIDER=groq` or `llm`, the provider receives
   versioned guidance and the document text and returns strict structured output.
   Any failure is classified into a safe reason code and falls back to deterministic
   results with `fallback_flag=true`.
4. **Verification** — any LLM finding with missing evidence or a quote not found in the
   document is discarded; guideline keys are validated against seeded guidance rows;
   model confidence is ignored and stripped.
5. **Scoring** — deterministic `evaluate_score` combines findings and check coverage
   (`SCORING_METHODOLOGY.md`).
6. **Persistence & capability** — report stored with token hash and expiry; plaintext
   token returned once in the create response. Subsequent reads/deletes/improvements
   require `X-Report-Token`.

## 4. Frontend modules

| Path | Responsibility |
|---|---|
| `frontend/src/App.jsx` | Routes: `/`, `/analyze`, `/report/:analysisId`, `/report`, `/history`, `/results` (redirect), `/about`, `/responsible-ai`, `*`. |
| `frontend/src/context/AnalysisContext.jsx` | Analysis state, API calls, history/token storage actions. |
| `frontend/src/api/client.js` | Fetch wrapper, `ApiError`, token sent only via `X-Report-Token` header. |
| `frontend/src/utils/reportStore.js` | LocalStorage history/token store with expiry pruning, newest-first ordering, max 25 entries. |
| `frontend/src/utils/exportReport.js` | Escaped standalone HTML export, JSON export stripping `capability_token`, safe filenames, print. |
| `frontend/src/pages/Report.jsx` | Refresh-safe report view, provenance/coverage panels, improvement assistant, export/print/delete. |
| `frontend/src/pages/ReportHistory.jsx` | Saved-report list, open, delete/clear. |
| `frontend/src/pages/Analyze.jsx` | Text/PDF submission, creates history entry, navigates to `/report/:id`. |
| `frontend/src/components/` | `Layout`, `ScoreGauge`, `BarrierCard`, `CoveragePanel`, `ProvenancePanel`, `ImprovementPanel`, badges. |
| `frontend/public/staticwebapp.config.json` | SPA navigation fallback and security headers for Azure Static Web Apps. |
| `frontend/nginx.conf` | SPA fallback and security headers for the container image. |

Report URLs contain only the analysis UUID. Capability tokens live in browser
localStorage and are never placed in URLs, exports, or logs.

## 5. Data and guidance

- `data/guidelines/guidelines.json` holds twelve versioned entries (`gl-001`–`gl-012`,
  `guidance_type: "samanta_guidance"`). They are seeded idempotently by key and version
  at startup and when `/api/guidelines` is requested.
- `evaluation/` contains `golden_cases.json`, `evaluate.py`, and generated results in
  `evaluation/results/`.

## 6. Architecture decisions

Significant choices and trade-offs are recorded in `DECISIONS.md`.
