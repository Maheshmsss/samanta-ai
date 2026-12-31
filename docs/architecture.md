# Architecture

> This page has been superseded by [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md),
> which reflects the current platform (twelve deterministic checks, provider fallback,
> capability-token access, coverage-gated scoring, versioned guidance, and evaluation
> harness). The summary below is kept for quick orientation.

```
INPUT (PDF or pasted text)
  └─ PDF extraction / text cleaning        backend/app/services/pdf_service.py (PyMuPDF)
       └─ Deterministic 12-check engine    backend/app/ai/deterministic.py + services/nlp_service.py
            └─ Optional LLM provider       backend/app/ai/groq_provider.py (Groq) / legacy_provider.py
                 └─ Evidence + guideline verification   backend/app/services/ai_service.py
                      └─ Coverage-gated scoring           backend/app/services/scoring_service.py
                           └─ Persist Analysis + Barriers + capability token hash
                                └─ FastAPI response (provenance, coverage, checks, findings)
```

- **Frontend:** React 19 + Vite + Tailwind SPA, routes `/analyze`, `/report/:analysisId`,
  `/history`, `/about`, `/responsible-ai`; localStorage history/token store; HTML/JSON
  export and print.
- **Backend:** FastAPI on Python 3.12, SQLAlchemy + Alembic on SQLite, modular providers
  with strict schema and recorded fallback provenance, privacy-safe LangSmith tracing,
  structured JSON logs, in-process metrics and rate limiting.
- **Guidance:** twelve versioned Samanta guidance entries (`data/guidelines/guidelines.json`),
  validated on citation; curated key mapping + category metadata retrieval (no
  BM25/vector store by evaluation decision).
- **Evaluation:** `evaluation/evaluate.py` offline deterministic harness and retrieval
  comparison.
- **Deployment:** container images for backend/frontend, `docker-compose.yml` for a
  production-like local stack, Azure Static Web Apps + managed Linux container target,
  GitHub Actions CI.

See also: `SECURITY_AND_PRIVACY.md`, `SCORING_METHODOLOGY.md`, `RAG_AND_GUIDELINES.md`,
`AI_PROVENANCE.md`, `AI_PROVIDER_AND_GROQ.md`, `TESTING_AND_EVALUATION.md`,
`DEPLOYMENT.md`, `DECISIONS.md`, `OPERATIONS_RUNBOOK.md`, `IMPLEMENTATION_ROADMAP.md`.
