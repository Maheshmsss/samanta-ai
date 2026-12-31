"""Tests for the fact-preserving improvement assistant and its API."""
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.services import improvement_service

client = TestClient(app)

NOTICE_TEXT = (
    "Applicants shall furnish the requisite documents through the designated digital "
    "portal prior to 15 August 2026. The application fee is Rs. 500 and receipts are "
    "sent by email to help@example.gov or by phone at 1800-000-2222. Failure to submit "
    "the documents in time may result in disqualification of the application."
)


def make_analysis_and_barrier(
    *,
    text=NOTICE_TEXT,
    evidence=None,
    title="Formal/legal phrasing detected",
    category="language_accessibility",
):
    analysis = SimpleNamespace(extracted_text=text)
    barrier = SimpleNamespace(
        id="barrier-1",
        finding_id="finding-1",
        evidence=evidence,
        title=title,
        category=category,
    )
    return analysis, barrier


def test_extract_facts_finds_dates_contacts_amounts_and_urls():
    text = (
        "Apply before 15 August 2026 at https://example.gov/form or email "
        "help@example.gov, call +91 98765 43210, fee Rs. 1,500 (₹500 deposit) "
        "on 2026-07-01 at 10:30 am."
    )
    facts = {fact.lower() for fact in improvement_service.extract_facts(text)}
    joined = " | ".join(sorted(facts))
    assert "15 august 2026" in joined
    assert "2026-07-01" in joined
    assert "https://example.gov/form" in joined
    assert "help@example.gov" in joined
    assert "rs. 1,500" in joined or "1,500" in joined
    assert "10:30 am" in joined
    assert any("98765" in fact for fact in facts)


def test_facts_preserved_detects_missing_and_normalizes_whitespace():
    facts = ["15 August 2026", "Rs. 500"]
    assert improvement_service.facts_preserved(
        facts, "Submit before 15   august   2026 and pay Rs. 500."
    ) == (True, [])
    ok, missing = improvement_service.facts_preserved(facts, "Submit before 15 August 2026.")
    assert ok is False
    assert missing == ["Rs. 500"]


def test_rewrite_preserves_facts_and_requires_human_review():
    # Point at the fee sentence so the selected excerpt contains date, amount,
    # email, and phone facts that must survive the rewrite.
    analysis, barrier = make_analysis_and_barrier(evidence="Rs. 500")
    result = improvement_service.build_improvement_suggestion(analysis, barrier)

    assert result.finding_id == "finding-1"
    assert result.fact_preservation_verified is True
    assert result.requires_human_review is False
    assert result.changes
    assert "15 August 2026" in result.preserved_facts
    assert "Rs. 500" in result.preserved_facts
    # The rewrite replaces formal terms but preserves all detected facts.
    assert "shall furnish" not in result.improved_text
    assert "15 August 2026" in result.improved_text
    assert "Rs. 500" in result.improved_text
    assert "help@example.gov" in result.improved_text
    assert "human must review" in result.message.lower()
    # Original document text is untouched.
    assert analysis.extracted_text == NOTICE_TEXT


def test_missing_information_finding_adds_marked_placeholder_and_flags_review():
    analysis, barrier = make_analysis_and_barrier(
        evidence=None,
        title="Deadline is not clearly stated",
        category="instruction_clarity",
    )
    result = improvement_service.build_improvement_suggestion(analysis, barrier)

    assert result.requires_human_review is True
    assert "[Document owner to add:" in result.improved_text
    assert "placeholder is not verified content" in result.improved_text
    assert any("placeholder" in change.lower() for change in result.changes)


def test_no_safe_rewrite_returns_original_and_flags_review():
    analysis, barrier = make_analysis_and_barrier(
        text="Applications close on 30 June 2026. Contact the office for details.",
        evidence=None,
        title="Vague deadline",
        category="instruction_clarity",
    )
    result = improvement_service.build_improvement_suggestion(analysis, barrier)

    assert result.original_text == result.improved_text
    assert result.requires_human_review is True
    assert "No safe automatic rewrite" in result.changes[0]


def test_rewrite_splits_long_sentence_at_semicolon_without_dropping_content():
    text = (
        "Students must bring their identity card; they must also bring a copy of the "
        "admission letter and the fee receipt issued by the office on 1 July 2026; "
        "late submissions will not be accepted under any circumstances whatsoever."
    )
    analysis, barrier = make_analysis_and_barrier(
        text=text,
        evidence=None,
        title="Complex vocabulary",
        category="readability",
    )
    result = improvement_service.build_improvement_suggestion(analysis, barrier)
    assert result.fact_preservation_verified is True
    assert "1 July 2026" in result.improved_text
    assert result.improved_text.count(".") >= 2


def test_improve_endpoint_requires_capability_and_known_finding():
    created = client.post("/api/analyze", data={"text": NOTICE_TEXT})
    assert created.status_code == 200
    report = created.json()
    analysis_id = report["analysis_id"]
    token = report["capability_token"]

    barrier = next(b for b in report["barriers"] if b["finding_id"])

    no_token = client.post(
        f"/api/analysis/{analysis_id}/improve",
        json={"finding_id": barrier["finding_id"]},
    )
    assert no_token.status_code == 404

    wrong_token = client.post(
        f"/api/analysis/{analysis_id}/improve",
        headers={"X-Report-Token": "not-the-token"},
        json={"finding_id": barrier["finding_id"]},
    )
    assert wrong_token.status_code == 404

    unknown_finding = client.post(
        f"/api/analysis/{analysis_id}/improve",
        headers={"X-Report-Token": token},
        json={"finding_id": "does-not-exist"},
    )
    assert unknown_finding.status_code == 404

    ok = client.post(
        f"/api/analysis/{analysis_id}/improve",
        headers={"X-Report-Token": token},
        json={"finding_id": barrier["finding_id"]},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["finding_id"] == barrier["finding_id"]
    assert body["original_text"]
    assert body["improved_text"]
    assert isinstance(body["fact_preservation_verified"], bool)
    assert isinstance(body["requires_human_review"], bool)
    assert "human" in body["message"].lower()

    # The stored report is unchanged by requesting a suggestion.
    unchanged = client.get(
        f"/api/analysis/{analysis_id}", headers={"X-Report-Token": token}
    )
    assert unchanged.status_code == 200
    assert unchanged.json()["extracted_text_preview"].startswith("Applicants shall furnish")
