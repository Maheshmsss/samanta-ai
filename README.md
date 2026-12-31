# Samanta AI

**AI-Powered Inclusion & Accessibility Gap Auditor**

> "Do not judge people. Identify barriers in the system."

Samanta AI analyses public and community-service documents (PDF or pasted text) and
identifies accessibility barriers in the **document and service**, never in the reader.
It began as a 1M1B "AI for Sustainability" Virtual Internship project and has been
evolved into a tested, documented platform.

## 1. Problem and approach

Scholarship notices, health advisories, and admission notices are often written in
complicated language with unclear steps and missing information. A person who qualifies
for a benefit may still be unable to understand or complete the application. This
especially affects people with lower literacy, regional-language speakers, elderly
readers, people with disabilities, and people with limited digital access.

Samanta AI checks six barrier categories across **twelve registered checks** (language
accessibility, readability, instruction clarity, visual/document accessibility, digital
accessibility, and information completeness), reports which checks could be assessed
(coverage), and only shows a numeric score when coverage is at least 70%. Every report
records honest provider provenance.

## 2. Features

- **Analyze PDF or pasted text** with validated uploads (signature check, size/page
  limits, encryption rejection, timeouts).
- **Deterministic 12-check engine** that always runs and works fully offline.
- **Groq primary provider** via `langchain-groq` (`GROQ_MODEL=openai/gpt-oss-120b`) with
  strict structured output; automatic deterministic fallback with a safe, recorded reason
  code. Legacy OpenAI-compatible provider retained as `AI_PROVIDER=llm`.
- **Coverage separate from score**: below 70% coverage the report shows
  **"Limited assessment"** with no numeric score; 100 requires complete coverage.
  English-only checks; unsupported scripts are marked not assessed.
- **Evidence-based findings** with detection method, evidence strength, assessment
  status, and validated **Samanta guidance** citations (`gl-001`–`gl-012`, versioned; not
  legal or WCAG certification).
- **Improvement assistant** for selected excerpts with fact-preservation verification
  (dates, numbers, emails, URLs, currency, phone numbers) and mandatory human review.
- **Refresh-safe report URLs** (`/report/:analysisId`), saved report history, explicit
  deletion, HTML/JSON export and print.
- **Privacy and security**: anonymous reports protected by high-entropy capability
  tokens (stored only as hashes, sent via `X-Report-Token` header, never in URLs),
  24-hour default retention with automatic purge, rate limiting, structured JSON logs,
  and metadata-only LangSmith tracing when enabled.
- **Versioned guidance knowledge base** with curated citations and evaluated retrieval.
- **Deployment assets**: production Dockerfiles, nginx/SWA configs, docker-compose, and
  GitHub Actions CI (backend tests, frontend lint/test/build, Playwright E2E).

## 3. Architecture

See [docs/PROJECT_ARCHITECTURE.md](docs/PROJECT_ARCHITECTURE.md) for the full module map.
Summary:

```
Frontend (React 19 + Vite + Tailwind SPA)
   │  fetch; capability token in X-Report-Token header only
   ▼
Backend (FastAPI, Python 3.12)
   ├─ PDF/text extraction (PyMuPDF, limits/timeouts)
   ├─ Deterministic 12-check engine + NLP/readability signals
   ├─ Optional provider: Groq (langchain-groq) / legacy OpenAI-compatible
   ├─ Evidence verification + guidance validation + provenance
   ├─ Coverage-gated deterministic scoring (pure Python)
   ├─ Improvement assistant (fact-preserving, human review required)
   └─ SQLite + Alembic (analyses, barriers, guidelines)
```

## 4. Technology stack

| Layer | Stack |
|---|---|
| Frontend | React 19, Vite 8, Tailwind CSS, react-router-dom 7 |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic |
| AI | Groq (`langchain-groq==1.2.1`, `GROQ_MODEL=openai/gpt-oss-120b`), legacy OpenAI-compatible adapter, deterministic offline engine |
| Document processing | PyMuPDF |
| Database | SQLite (initial single-instance database) |
| Observability | Structured JSON logs, in-process metrics, optional metadata-only LangSmith tracing |
| Testing | pytest, Vitest + Testing Library, Playwright |

## 5. Local setup

Prerequisites: Python 3.12, Node.js 22 (Node 20+ likely works), npm.

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env            # local-only config; .env is gitignored
```

`backend/.env` is loaded relative to the backend package (regardless of the directory
you start uvicorn from), and process environment variables override it.

- **Offline mode:** set `AI_PROVIDER=deterministic` (alias `mock`) in `backend/.env`.
- **Live Groq:** keep `AI_PROVIDER=groq`, `GROQ_MODEL=openai/gpt-oss-120b`, and put your
  own key in `GROQ_API_KEY` inside `backend/.env` (never in `.env.example`, source code,
  logs, or git). Missing/invalid keys fall back to deterministic with a recorded reason.
- **LangSmith (optional):** leave `LANGSMITH_TRACING=false` unless you explicitly need
  metadata-only traces; see `docs/OPERATIONS_RUNBOOK.md`.

Run:

```bash
uvicorn app.main:app --reload --port 8000
```

- API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs
- Health: http://localhost:8000/api/health
- Readiness: http://localhost:8000/api/ready

Database migrations run automatically on startup (`alembic upgrade head`).

### Frontend

```bash
cd frontend
npm install
cp .env.example .env            # sets VITE_API_BASE_URL=http://localhost:8000
npm run dev
```

- App: http://localhost:5173

### Docker Compose (production-like local stack)

```bash
docker compose up --build
```

- Frontend: http://localhost:8080
- Backend: http://localhost:8000
- Uses deterministic mode by default; set `AI_PROVIDER=groq` and `GROQ_API_KEY` to test
  Groq. Docker image builds were not run in the development environment (no daemon).

## 6. Configuration

Full list in [backend/.env.example](backend/.env.example). Key variables:

| Variable | Default | Description |
|---|---|---|
| `AI_PROVIDER` | `groq` | `groq`, `deterministic`/`mock` (offline), or `llm` (legacy). |
| `GROQ_API_KEY` | empty | Groq API key (secret). Missing key → deterministic fallback with recorded reason. |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Groq model id. |
| `GROQ_TIMEOUT_SECONDS`, `GROQ_MAX_RETRIES`, `GROQ_MAX_TOKENS` | 30, 2, 8192 | Groq call settings (8192 leaves completion headroom for reasoning + strict JSON). |
| `LLM_API_KEY`, `LLM_API_BASE_URL`, `LLM_MODEL`, `LLM_TIMEOUT_SECONDS` | — | Legacy OpenAI-compatible adapter only. |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_ENDPOINT` | off/empty | Metadata-only tracing; inputs/outputs always hidden. |
| `DATABASE_URL` | `sqlite:///./samanta.db` | SQLAlchemy URL. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed origins. |
| `MAX_UPLOAD_SIZE_MB`, `MAX_TEXT_LENGTH`, `MAX_PDF_PAGES` | 10, 100000, 50 | Input limits. |
| `PDF_PROCESSING_TIMEOUT_SECONDS`, `AI_PROCESSING_TIMEOUT_SECONDS` | 30, 120 | Processing timeouts. |
| `REPORT_TTL_HOURS`, `CLEANUP_INTERVAL_SECONDS` | 24, 3600 | Report retention and purge cadence. |
| `RATE_LIMIT_ENABLED`, `RATE_LIMIT_ANALYZE_PER_MINUTE`, `RATE_LIMIT_GENERAL_PER_MINUTE` | true, 10, 120 | In-memory per-process rate limits. |
| `GUIDELINES_PATH` | repo `data/guidelines/guidelines.json` | Optional guidance override. |
| `LOG_LEVEL` | `INFO` | JSON log level. |

Frontend: `VITE_API_BASE_URL` (default `http://localhost:8000`) is baked at build time.

**Never commit a real `.env` file or API key.** Only `.env.example` files are tracked.

## 7. Testing and evaluation

```bash
# Backend
cd backend
pytest -q
# Fresh migration check
alembic upgrade head

# Frontend
cd frontend
npm run lint
npm test
npm run build
npm audit
npm audit --omit=dev

# End-to-end + automated accessibility checks
# (starts deterministic backend + Vite dev server automatically)
SAMANTA_PYTHON=/path/to/python npm run test:e2e

# Offline evaluation harness
python evaluation/evaluate.py --output evaluation/results/latest.json --markdown evaluation/results/summary.md

# Live Groq evaluation (synthetic cases only; uses configured backend/.env; never prints key/text)
python evaluation/evaluate_live.py --output evaluation/results/live_groq_latest.json --markdown evaluation/results/live_groq_summary.md
```

Measured in this working tree (2026-12-31):

- Backend: **100 passed** (5 third-party deprecation warnings).
- Frontend: **29 tests passed**, lint clean, production build succeeds, `npm audit` and
  `npm audit --omit=dev` report 0 vulnerabilities.
- Playwright E2E: **9 passed** — 4 report-flow/security specs and 5 automated
  accessibility specs (semantics, skip link/keyboard focus, error alerts, contrast,
  responsive overflow, report announcements/dialog).
- Offline evaluation: 17 synthetic cases, 197 labelled checks, deterministic check
  accuracy 1.0 on this dataset, score/coverage/guidance invariants pass; retrieval
  decision keeps curated keys and does not add BM25/vector search.
- Live Groq: 15 cases evaluated (`openai/gpt-oss-120b`, no fallbacks). LLM category
  precision 0.6977 / recall 0.8571 / F1 0.7692; accepted evidence 52/52 valid (1 quote
  rejected by gate); prompt-injection and key/system-prompt leak checks passed; repeated
  cases showed low consistency (mean Jaccard 0.5833). Weak live precision and
  consistency are documented limitations, not hidden.
- Docker builds/runtime, live LangSmith tracing, cloud deployment, and manual
  screen-reader/cross-browser/cross-device accessibility checks were **not run** (Docker
  daemon unavailable; manual checks require human testers). See
  [docs/TESTING_AND_EVALUATION.md](docs/TESTING_AND_EVALUATION.md) for details and
  interpretation caveats.

## 8. API summary

Interactive docs: `/docs`. Written reference: [docs/api.md](docs/api.md).

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `POST` | `/api/analyze` | none (rate limited) | Analyze PDF or text. Returns report plus `capability_token` once. |
| `GET` | `/api/analysis/{id}` | `X-Report-Token` | Retrieve report. |
| `DELETE` | `/api/analysis/{id}` | `X-Report-Token` | Delete report immediately. |
| `POST` | `/api/analysis/{id}/improve` | `X-Report-Token` | Fact-checked excerpt suggestion for a finding. |
| `GET` | `/api/health` | none | Liveness and provider mode. |
| `GET` | `/api/ready` | none | DB readiness and provider configuration status. |
| `GET` | `/api/guidelines` | none | Twelve versioned Samanta guidance entries. |
| `GET` | `/api/metrics` | none | In-process counters/latency (no document content). |

## 9. Demo

Start backend and frontend (or `docker compose up --build`), open the app, choose
**Analyze**, paste one of the sample notices or upload a PDF, and review the report.
Four fictional demo documents live in `data/demo_documents/`. Demo flow and expected
outcomes are in [docs/demo_script.md](docs/demo_script.md) and
[docs/TESTING_AND_EVALUATION.md](docs/TESTING_AND_EVALUATION.md).

## 10. Responsible AI, privacy, and limitations

See [docs/responsible_ai.md](docs/responsible_ai.md),
[docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md), and the in-app Responsible
AI page. Key points:

- Documents and reports are stored up to 24 hours by default (configurable) and can be
  deleted explicitly; reports are accessible only with the browser-held capability token.
- Groq mode sends document text to Groq. Deterministic mode sends nothing externally.
- The score is deterministic, explainable, and not a legal/WCAG compliance certification.
- Rule checks are English-only heuristics; unsupported scripts are marked not assessed
  with no score. Readability formulas may be less accurate for Indian English or
  code-mixed text.
- Improvement suggestions are conservative, never modify the original document, and
  require human review.
- Do not paste documents containing other people's personal data without a lawful basis.

## 11. Documentation

| Document | Contents |
|---|---|
| [docs/PROJECT_ARCHITECTURE.md](docs/PROJECT_ARCHITECTURE.md) | System topology, modules, pipeline, frontend structure. |
| [docs/IMPLEMENTATION_ROADMAP.md](docs/IMPLEMENTATION_ROADMAP.md) | Six-phase work completed and remaining/blocked items. |
| [docs/AI_PROVIDER_AND_GROQ.md](docs/AI_PROVIDER_AND_GROQ.md) | Provider modes, Groq config, schema, fallback reasons. |
| [docs/AI_PROVENANCE.md](docs/AI_PROVENANCE.md) | Provenance fields, confidence policy, verification rules. |
| [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md) | Capability tokens, retention, upload hardening, logging/tracing privacy. |
| [docs/SCORING_METHODOLOGY.md](docs/SCORING_METHODOLOGY.md) | Coverage gating, deductions, labels, twelve checks, worked examples. |
| [docs/RAG_AND_GUIDELINES.md](docs/RAG_AND_GUIDELINES.md) | Versioned guidance, retrieval design, BM25/vector decision. |
| [docs/TESTING_AND_EVALUATION.md](docs/TESTING_AND_EVALUATION.md) | How to run tests, measured results, evaluation metrics and caveats. |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Local Docker stack, Azure SWA + container topology, CI, checklist. |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Recorded architecture and product decisions with trade-offs. |
| [docs/OPERATIONS_RUNBOOK.md](docs/OPERATIONS_RUNBOOK.md) | Health checks, troubleshooting, migrations, backup, upgrades. |
| [docs/api.md](docs/api.md) | Endpoint request/response reference. |
| [docs/responsible_ai.md](docs/responsible_ai.md) | Fairness, transparency, privacy, bias, limitations. |

## 12. Project structure

```
samanta-ai/
├── backend/                FastAPI app, AI providers, services, Alembic migrations, tests
│   ├── app/ai/             deterministic engine, Groq + legacy providers, prompts, schemas
│   ├── app/services/       analysis, scoring, RAG, PDF, improvement, capability, observability
│   ├── alembic/            migration history
│   └── tests/              pytest suite
├── frontend/               React + Vite + Tailwind SPA
│   ├── src/                pages, components, context, hooks, utils, unit/component tests
│   ├── e2e/                Playwright browser tests
│   └── public/             static assets incl. staticwebapp.config.json
├── data/
│   ├── demo_documents/     fictional sample notices
│   └── guidelines/         versioned Samanta guidance JSON
├── evaluation/             golden cases, offline evaluation harness, stored results
├── docs/                   architecture, security, scoring, provider, deployment, runbook
├── .github/workflows/      CI workflow (plus original untouched SWA workflow)
├── docker-compose.yml      production-like local stack
└── README.md
```
