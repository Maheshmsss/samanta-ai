# Deployment

This guide covers local container deployment, CI, and the intended Azure topology.
**No cloud resource has been created or deployed.** Azure deployment requires owner
approval, credentials, and paid resources.

## 1. Components

| Component | Artifact | Target |
|---|---|---|
| Backend API | `backend/Dockerfile` (repo-root build context) | Managed Linux container (e.g. Azure Container Apps) with a persistent volume for SQLite. |
| Frontend SPA | `frontend/Dockerfile` (nginx) or static build | Azure Static Web Apps, or any static host with SPA fallback. |
| Database | SQLite file in `/data/samanta.db` | Mounted persistent volume. Single-instance only. |

## 2. Local production-like stack

Requirements: Docker Engine / Docker Desktop with a running daemon, Docker Compose v2.

```bash
docker compose up --build
```

- Frontend: http://localhost:8080
- Backend: http://localhost:8000
- Default provider: offline deterministic (`AI_PROVIDER=deterministic`).
- Enable Groq: set `AI_PROVIDER=groq`, `GROQ_API_KEY=...` (and optionally
  `GROQ_MODEL=openai/gpt-oss-120b`) in the environment or a root `.env`, then
  `docker compose up --build`. A missing/invalid key falls back to deterministic with a
  recorded reason.
- SQLite lives on the `samanta-data` named volume mounted at `/data`.

### Manual image builds

```bash
# Backend (build from repository root so data/guidelines is included)
docker build -f backend/Dockerfile -t samanta-backend .

# Frontend (VITE_API_BASE_URL is baked at build time)
docker build --build-arg VITE_API_BASE_URL=https://api.example.org -t samanta-frontend ./frontend
```

Backend image: Python 3.12-slim, non-root `samanta` user, dependencies from pinned
`requirements.txt`, app + migrations + `data/guidelines` copied in, healthcheck against
`/api/health`, uvicorn with `--proxy-headers` on `$PORT`. On startup the app runs Alembic
migrations and seeds guidelines automatically.

Frontend image: multi-stage Node 22 build (`npm ci`, `npm run build`) into
`nginxinc/nginx-unprivileged:1.27-alpine` serving `dist/` on port 8080 with SPA fallback
and security headers (`frontend/nginx.conf`). `VITE_API_BASE_URL` is baked at build time;
leave it empty only if the API is served under the same origin via a reverse proxy.
`frontend/.dockerignore` excludes `node_modules`, `dist`, local `.env` files, coverage,
and Playwright artifacts from the frontend build context. The root `.dockerignore`
excludes `backend/.env`, databases, tests artifacts, and docs from the backend build
context.

### Verification status

Docker CLI 29.8.2 is installed in the development environment, but the Docker daemon was
not available, so image builds and `docker compose up` were **not executed/verified**.
CI and local checks cover the underlying test suites; run the builds above before
deploying.

## 3. Azure Static Web Apps (frontend)

1. Build with `VITE_API_BASE_URL` set to the public backend URL.
2. `frontend/public/staticwebapp.config.json` is copied into `dist/` and provides:
   - `navigationFallback` rewrite to `/index.html` (excluding `/assets/*` and static
     files) so refreshing `/report/:analysisId` works;
   - security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`,
     `Permissions-Policy`, `Content-Security-Policy`).
3. App settings for the build: `VITE_API_BASE_URL=https://<backend-host>`.
4. The existing workflow
   `.github/workflows/azure-static-web-apps-yellow-cliff-02b266f10.yml` is the
   repository's original SWA workflow. It triggers on `main` and uses the existing
   `AZURE_STATIC_WEB_APPS_API_TOKEN_YELLOW_CLIFF_02B266F10` secret. It was intentionally
   left unchanged and was not triggered during this work. Ensure `app_location` points to
   `/frontend`, `output_location` to `dist`, and `api_location` is empty if using this
   workflow.

## 4. Backend container on Azure (recommended: Azure Container Apps)

1. Build and push `backend/Dockerfile` to Azure Container Registry (or GitHub Container
   Registry).
2. Create a Container Apps environment and app with:
   - external ingress on port 8000;
   - a persistent volume mounted at `/data` (SQLite database);
   - min/max replicas: **1** with SQLite (multiple replicas would diverge on the local
     file and in-memory rate limits). Use Azure Files or a single replica.
3. Environment variables / secrets (use Container Apps secrets, never commit):
   - `AI_PROVIDER=groq` (or `deterministic` for offline demo)
   - `GROQ_API_KEY` (secret), `GROQ_MODEL=openai/gpt-oss-120b`
   - `DATABASE_URL=sqlite:////data/samanta.db` (already the image default)
   - `GUIDELINES_PATH=/app/data/guidelines/guidelines.json`
   - `CORS_ORIGINS=https://<static-web-app-host>`
   - `REPORT_TTL_HOURS=24`, `RATE_LIMIT_ENABLED=true`
   - Optional: `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY` (secret),
     `LANGSMITH_PROJECT=samanta-ai`, `LANGSMITH_ENDPOINT`
   - `LOG_LEVEL=INFO`
4. Configure health probes:
   - liveness: HTTP GET `/api/health`
   - readiness: HTTP GET `/api/ready` (checks DB; returns 503 when DB unavailable)
5. Restrict or monitor `/api/metrics` at the ingress/proxy if not desired publicly.
6. Set `VITE_API_BASE_URL` in the frontend build to the Container App FQDN and update
   `CORS_ORIGINS` to the SWA hostname. No wildcard origins.

### Scaling note

SQLite plus in-memory rate limiting assumes a single backend process/replica. For
horizontal scaling, migrate to a managed relational database and a shared rate limiter
before raising replicas; this is documented as future work in `DECISIONS.md`.

## 5. CI (`.github/workflows/ci.yml`)

Runs on pushes to `main` and `feature/**` and on pull requests to `main`:

- **backend**: Python 3.12, install `requirements-dev.txt`, run `alembic upgrade head`
  against a fresh SQLite URL with deterministic provider, then `pytest -q`.
- **frontend**: Node 22, `npm ci`, `npm run lint`, `npm test`, `npm run build` with a
  placeholder `VITE_API_BASE_URL`.
- **e2e**: after backend and frontend, installs both dependencies and Playwright
  Chromium with system deps, runs `npm run test:e2e` with `SAMANTA_PYTHON=python` and
  `CI=true`; uploads Playwright report/artifacts on failure.

CI is triggered by pushing the branch/PR. Its commands mirror the locally verified
commands in `TESTING_AND_EVALUATION.md` (backend migration + tests, frontend
lint/tests/build, Playwright E2E with automated accessibility checks). Check the
repository's GitHub Actions run for the pushed branch/PR for remote results; no
deployment job is included.

## 6. Configuration reference

See `backend/.env.example` for every variable and default. Key deployment variables:

| Variable | Notes |
|---|---|
| `AI_PROVIDER` | `groq` (default), `deterministic`/`mock`, `llm`. |
| `GROQ_API_KEY`, `GROQ_MODEL` | Secret; model defaults to `openai/gpt-oss-120b`. |
| `DATABASE_URL` | Default `sqlite:///./samanta.db`; container uses `sqlite:////data/samanta.db`. |
| `CORS_ORIGINS` | Comma-separated exact frontend origins. |
| `MAX_UPLOAD_SIZE_MB`, `MAX_PDF_PAGES`, `MAX_TEXT_LENGTH` | Input limits. |
| `PDF_PROCESSING_TIMEOUT_SECONDS`, `AI_PROCESSING_TIMEOUT_SECONDS` | Processing timeouts. |
| `REPORT_TTL_HOURS`, `CLEANUP_INTERVAL_SECONDS` | Retention and purge cadence. |
| `RATE_LIMIT_*` | In-memory limiter settings. |
| `LANGSMITH_*` | Optional metadata-only tracing. |
| `LOG_LEVEL` | JSON log level. |

## 7. Pre-deployment checklist

- [ ] `docker compose up --build` verified on a machine with a Docker daemon.
- [ ] Frontend built with the production `VITE_API_BASE_URL`; `/report/<id>` refresh
      tested behind the host.
- [ ] `CORS_ORIGINS` contains only the production frontend origin(s).
- [ ] `GROQ_API_KEY` stored as a secret; provider mode confirmed via `/api/ready` and a
      test analysis showing `actual_provider=groq`.
- [ ] Persistent `/data` volume confirmed; backup/retention expectations understood.
- [ ] TLS/HTTPS enforced by the platform ingress.
- [ ] Privacy notice updated if sending documents to Groq.
- [ ] No secrets committed; `.env` excluded.
