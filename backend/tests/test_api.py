import io

import fitz
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def make_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["demo_mode"] is True  # tests always run in mock/demo mode


def test_guidelines_endpoint_returns_list():
    response = client.get("/api/guidelines")
    assert response.status_code == 200
    guidelines = response.json()
    assert isinstance(guidelines, list)
    assert len(guidelines) > 0
    assert "category" in guidelines[0]


def test_analyze_with_text_input():
    payload = {
        "text": (
            "Applicants shall furnish the requisite documentation through the designated "
            "digital portal within the stipulated period."
        )
    }
    response = client.post("/api/analyze", data=payload)
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["score"] <= 100
    assert body["ai_mode"] == "mock"
    assert "analysis_id" in body
    assert isinstance(body["barriers"], list)


def test_analyze_with_empty_text_returns_400():
    response = client.post("/api/analyze", data={"text": ""})
    assert response.status_code == 400


def test_analyze_with_too_short_text_returns_400():
    response = client.post("/api/analyze", data={"text": "Hi"})
    assert response.status_code == 400


def test_analyze_with_invalid_file_type_returns_400():
    fake_file = io.BytesIO(b"not a real document")
    response = client.post(
        "/api/analyze",
        files={"file": ("document.txt", fake_file, "text/plain")},
    )
    assert response.status_code == 400


def test_analyze_with_valid_pdf():
    pdf_bytes = make_pdf_bytes(
        "Students must upload the required documents on the website before the deadline."
    )
    response = client.post(
        "/api/analyze",
        files={"file": ("notice.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["input_type"] == "pdf"
    assert body["filename"] == "notice.pdf"


def test_analyze_with_scanned_blank_pdf_returns_friendly_error():
    doc = fitz.open()
    doc.new_page()
    data = doc.tobytes()
    doc.close()
    response = client.post(
        "/api/analyze",
        files={"file": ("scanned.pdf", io.BytesIO(data), "application/pdf")},
    )
    assert response.status_code == 400
    assert "couldn't find readable text" in response.json()["detail"].lower()


def test_get_analysis_after_creation():
    payload = {"text": "Students must upload the required documents on the website before the deadline."}
    create_response = client.post("/api/analyze", data=payload)
    body = create_response.json()
    analysis_id = body["analysis_id"]
    token = body["capability_token"]
    assert token

    # Intentional Phase 2 security change: the report UUID alone is not authorization.
    unauthorized = client.get(f"/api/analysis/{analysis_id}")
    assert unauthorized.status_code == 404

    get_response = client.get(
        f"/api/analysis/{analysis_id}",
        headers={"X-Report-Token": token},
    )
    assert get_response.status_code == 200
    assert get_response.json()["analysis_id"] == analysis_id


def test_get_nonexistent_analysis_returns_404():
    response = client.get("/api/analysis/does-not-exist")
    assert response.status_code == 404


def test_analyze_with_neither_file_nor_text_returns_400():
    response = client.post("/api/analyze")
    assert response.status_code == 400
