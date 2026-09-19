import pytest

from app.database import SessionLocal, init_db
from app.services import ai_service
from app.services.rag_service import seed_guidelines


@pytest.fixture()
def db_session():
    init_db()
    session = SessionLocal()
    seed_guidelines(session)
    yield session
    session.close()


def test_llm_analyze_falls_back_to_mock_on_malformed_json(db_session, monkeypatch):
    def fake_call_llm(text, guidance):
        return {"not_valid": "missing required fields"}

    monkeypatch.setattr(ai_service, "_call_llm", fake_call_llm)
    result = ai_service._llm_analyze("Some document text to analyze here.", db_session)
    assert result.document_summary  # should still get a valid, usable result
    assert "demo analysis" in result.overall_reasoning.lower() or "demo mode" in result.overall_reasoning.lower()


def test_llm_analyze_falls_back_to_mock_on_network_error(db_session, monkeypatch):
    def fake_call_llm(text, guidance):
        raise ConnectionError("network unreachable")

    monkeypatch.setattr(ai_service, "_call_llm", fake_call_llm)
    result = ai_service._llm_analyze("Some document text to analyze here.", db_session)
    assert result.document_summary
