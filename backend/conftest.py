import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))

# Force deterministic mode + isolated test database for all tests.
os.environ["AI_PROVIDER"] = "mock"
os.environ["GROQ_API_KEY"] = ""
os.environ["LLM_API_KEY"] = ""
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["DATABASE_URL"] = "sqlite:///./test_samanta.db"

_TEST_DB = os.path.join(os.path.dirname(__file__), "test_samanta.db")
if os.path.exists(_TEST_DB):
    os.remove(_TEST_DB)


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    from app.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(scope="session", autouse=True)
def _prepare_database():
    from app.database import SessionLocal, init_db
    from app.services.rag_service import seed_guidelines

    init_db()
    db = SessionLocal()
    try:
        seed_guidelines(db)
    finally:
        db.close()
    yield
