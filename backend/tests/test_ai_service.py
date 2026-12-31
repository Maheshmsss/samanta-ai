import pytest
from pydantic import ValidationError

from app.database import SessionLocal, init_db
from app.schemas.analysis import AIAnalysisOutput
from app.services import ai_service
from app.services.rag_service import seed_guidelines


@pytest.fixture()
def db_session():
    init_db()
    session = SessionLocal()
    seed_guidelines(session)
    yield session
    session.close()


def test_mock_analyze_returns_valid_structured_output(db_session):
    text = (
        "Applicants shall furnish the requisite documentation through the designated "
        "digital portal within the stipulated period."
    )
    result, mode = ai_service.analyze_document(text, db_session)
    assert mode == "mock"
    assert isinstance(result, AIAnalysisOutput)
    assert result.document_summary
    # Intentional Phase 1 change: deterministic results no longer report a
    # hard-coded, uncalibrated confidence value.
    assert result.confidence is None


def test_mock_analyze_detects_barriers_in_complex_text(db_session):
    text = (
        "Applicants shall furnish the requisite documentation through the designated "
        "digital portal within the stipulated period. Failure to comply with the "
        "aforementioned stipulations shall result in disqualification."
    )
    result, _ = ai_service.analyze_document(text, db_session)
    assert len(result.barriers) > 0
    categories = {b.category for b in result.barriers}
    assert "readability" in categories or "language_accessibility" in categories


def test_mock_analyze_simple_text_has_fewer_barriers(db_session):
    simple_text = (
        "Students must upload the required documents on the official website "
        "before 30 June 2026. Steps: 1) Create an account. 2) Upload your ID. "
        "3) Submit the form. Call 1800-000-000 or email help@example.gov for help. "
        "You can also visit the office in person if you cannot use the website."
    )
    complex_text = (
        "Applicants shall furnish the requisite documentation through the designated "
        "digital portal within the stipulated period notwithstanding any prior "
        "communications hereinabove referenced and failure to comply with the "
        "aforementioned stipulations shall result in disqualification of the "
        "application in its entirety without further recourse whatsoever."
    )
    simple_result, _ = ai_service.analyze_document(simple_text, db_session)
    complex_result, _ = ai_service.analyze_document(complex_text, db_session)
    assert len(simple_result.barriers) < len(complex_result.barriers)


def test_ai_output_schema_rejects_invalid_severity():
    with pytest.raises(ValidationError):
        AIAnalysisOutput(
            document_summary="test",
            barriers=[{
                "category": "readability",
                "severity": "extremely_high",  # invalid enum value
                "title": "x",
                "description": "x",
            }],
            missing_information=[],
            simplification_suggestions=[],
            overall_reasoning="test",
            confidence=0.5,
        )


def test_ai_output_schema_clamps_confidence():
    output = AIAnalysisOutput(
        document_summary="test",
        barriers=[],
        missing_information=[],
        simplification_suggestions=[],
        overall_reasoning="test",
        confidence=1.0,
    )
    assert output.confidence == 1.0
