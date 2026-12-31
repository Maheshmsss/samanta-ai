"""
Database setup for Samanta AI.

SQLite remains the initial database. Schema changes are managed exclusively by
Alembic migrations; `init_db()` upgrades an empty or existing database safely
without dropping data.
"""
from pathlib import Path

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import get_settings

settings = get_settings()

# check_same_thread=False is required for SQLite when used with FastAPI's
# threaded request handling.
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

BACKEND_ROOT = Path(__file__).resolve().parents[1]
BASELINE_REVISION = "0001_baseline"
HEAD_REVISION = "head"


def get_db():
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_migrations(database_url: str | None = None) -> None:
    """Run Alembic migrations against `database_url` (defaults to settings)."""
    from alembic import command
    from alembic.config import Config

    url = database_url or settings.DATABASE_URL
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", url)

    check_engine = create_engine(
        url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {}
    )
    try:
        existing_tables = set(inspect(check_engine).get_table_names())
        # A database created by the v0.1 prototype has tables but no
        # alembic_version row. Stamp it as the baseline, then upgrade in place.
        if "analyses" in existing_tables and "alembic_version" not in existing_tables:
            command.stamp(config, BASELINE_REVISION)
    finally:
        check_engine.dispose()

    command.upgrade(config, HEAD_REVISION)


def init_db() -> None:
    """Create or migrate all tables without dropping existing data."""
    from app.models import analysis  # noqa: F401  (register models on Base)

    run_migrations(settings.DATABASE_URL)
