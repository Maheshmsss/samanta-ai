# Production image for the Samanta AI FastAPI backend.
# Build from the repository root so the versioned guidance data is included:
#   docker build -f backend/Dockerfile -t samanta-backend .
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000 \
    GUIDELINES_PATH=/app/data/guidelines/guidelines.json \
    DATABASE_URL=sqlite:////data/samanta.db

WORKDIR /app

RUN groupadd --system samanta \
    && useradd --system --gid samanta --create-home --home-dir /home/samanta samanta

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY backend/alembic ./alembic
COPY backend/alembic.ini ./alembic.ini
COPY data/guidelines ./data/guidelines

RUN mkdir -p /data && chown -R samanta:samanta /app /data

USER samanta

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)"

# --proxy-headers lets the app read X-Forwarded-* headers from the platform
# ingress; SQLite lives on the mounted /data volume for single-instance use.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
