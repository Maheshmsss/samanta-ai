from datetime import timedelta

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models.analysis import Analysis, Barrier, utcnow
from app.services import capability_service

client = TestClient(app)

TEXT = (
    "Students must upload the required documents on the official website before 30 June 2026. "
    "Call 1800-000-000 or email help@example.gov for help. You can also visit the office in person."
)


def create_report():
    response = client.post("/api/analyze", data={"text": TEXT})
    assert response.status_code == 200
    return response.json()


def test_capability_required_for_retrieval_and_stored_only_as_hash():
    body = create_report()
    analysis_id = body["analysis_id"]
    token = body["capability_token"]
    assert token and body["actual_provider"] == "deterministic"
    assert body["fallback_flag"] is False
    assert body["expires_at"] is not None

    db = SessionLocal()
    try:
        row = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        assert row is not None
        assert row.capability_token_hash != token
        assert row.capability_token_hash == capability_service.hash_token(token)
        assert row.extracted_text == TEXT
    finally:
        db.close()

    assert client.get(f"/api/analysis/{analysis_id}").status_code == 404
    assert (
        client.get(
            f"/api/analysis/{analysis_id}",
            headers={"X-Report-Token": "wrong-token"},
        ).status_code
        == 404
    )
    # Query-string tokens are not accepted.
    assert client.get(f"/api/analysis/{analysis_id}?token={token}").status_code == 404

    ok = client.get(f"/api/analysis/{analysis_id}", headers={"X-Report-Token": token})
    assert ok.status_code == 200
    assert ok.json()["analysis_id"] == analysis_id
    assert ok.json()["capability_token"] is None


def test_capability_required_for_delete_and_delete_removes_barriers():
    body = create_report()
    analysis_id = body["analysis_id"]
    token = body["capability_token"]

    assert client.delete(f"/api/analysis/{analysis_id}").status_code == 404
    assert (
        client.delete(
            f"/api/analysis/{analysis_id}", headers={"X-Report-Token": "wrong"}
        ).status_code
        == 404
    )
    assert (
        client.get(f"/api/analysis/{analysis_id}", headers={"X-Report-Token": token}).status_code
        == 200
    )

    deleted = client.delete(
        f"/api/analysis/{analysis_id}", headers={"X-Report-Token": token}
    )
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": True, "analysis_id": analysis_id}
    assert (
        client.get(f"/api/analysis/{analysis_id}", headers={"X-Report-Token": token}).status_code
        == 404
    )

    db = SessionLocal()
    try:
        assert db.query(Analysis).filter(Analysis.id == analysis_id).first() is None
        assert db.query(Barrier).filter(Barrier.analysis_id == analysis_id).count() == 0
    finally:
        db.close()


def test_expired_report_is_not_retrievable_and_is_cleaned_up():
    body = create_report()
    analysis_id = body["analysis_id"]
    token = body["capability_token"]

    db = SessionLocal()
    try:
        row = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        row.expires_at = utcnow() - timedelta(minutes=1)
        db.commit()
    finally:
        db.close()

    assert (
        client.get(f"/api/analysis/{analysis_id}", headers={"X-Report-Token": token}).status_code
        == 404
    )
    db = SessionLocal()
    try:
        assert db.query(Analysis).filter(Analysis.id == analysis_id).first() is None
        assert db.query(Barrier).filter(Barrier.analysis_id == analysis_id).count() == 0
    finally:
        db.close()


def test_purge_expired_analyses_only_removes_expired_reports():
    db = SessionLocal()
    try:
        expired = Analysis(
            filename="old.pdf",
            input_type="text",
            extracted_text="old text",
            score=50,
            ai_mode="mock",
            capability_token_hash="hash1",
            expires_at=utcnow() - timedelta(hours=1),
            requested_provider="deterministic",
            actual_provider="deterministic",
            model_name="deterministic-rules-v1",
        )
        active = Analysis(
            filename="new.pdf",
            input_type="text",
            extracted_text="new text",
            score=90,
            ai_mode="mock",
            capability_token_hash="hash2",
            expires_at=utcnow() + timedelta(hours=1),
            requested_provider="deterministic",
            actual_provider="deterministic",
            model_name="deterministic-rules-v1",
        )
        db.add_all([expired, active])
        db.flush()
        db.add(
            Barrier(
                analysis_id=expired.id,
                category="readability",
                severity="low",
                title="Old barrier",
                description="desc",
            )
        )
        db.commit()
        expired_id, active_id = expired.id, active.id

        deleted = capability_service.purge_expired_analyses(db)
        assert deleted >= 1
        assert db.query(Analysis).filter(Analysis.id == expired_id).first() is None
        assert db.query(Barrier).filter(Barrier.analysis_id == expired_id).count() == 0
        assert db.query(Analysis).filter(Analysis.id == active_id).first() is not None
    finally:
        db.close()


def test_no_public_report_listing_endpoint():
    response = client.get("/api/analysis")
    assert response.status_code in (404, 405)
