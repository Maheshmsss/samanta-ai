"""Tests for the twelve deterministic checks, coverage, and script handling."""
from fastapi.testclient import TestClient

from app.ai.deterministic import CHECK_LABELS, TOTAL_CHECKS
from app.main import app

client = TestClient(app)

EXPECTED_CHECK_IDS = set(CHECK_LABELS)
assert len(EXPECTED_CHECK_IDS) == TOTAL_CHECKS == 12

COMPLEX_NOTICE = (
    "NOTIFICATION REGARDING SCHOLARSHIP SCHEME\n\n"
    "Applicants shall furnish the requisite documentation through the designated digital "
    "portal within the stipulated period, notwithstanding any prior communications "
    "hereinabove referenced. Candidates possessing the requisite eligibility criteria "
    "are hereby directed to submit their application in its entirety prior to the "
    "culmination of the specified window.\n\n"
    "Failure to comply with the aforementioned stipulations shall result in "
    "disqualification of the application without further recourse."
)


def analyze(text: str):
    response = client.post("/api/analyze", data={"text": text})
    assert response.status_code == 200, response.text
    return response.json()


def test_complex_notice_runs_all_twelve_check_ids():
    report = analyze(COMPLEX_NOTICE)
    assert report["actual_provider"] == "deterministic"
    assert report["fallback_flag"] is False
    assert report["total_checks"] == 12
    assert len(report["checks"]) == 12
    assert {check["check_id"] for check in report["checks"]} == EXPECTED_CHECK_IDS
    assert report["coverage_percent"] > 0
    assert isinstance(report["score"], int)
    assert report["score_label"] != "Limited assessment"
    assert len(report["barriers"]) > 0

    for barrier in report["barriers"]:
        assert barrier["finding_id"]
        assert barrier["check_id"] in EXPECTED_CHECK_IDS
        assert barrier["assessment_status"] in {"observed", "inferred"}
        assert barrier["detection_method"] == "deterministic_rule"
        assert barrier["evidence_strength"] in {"strong", "moderate", "weak"}
        for reference in barrier["guideline_references"]:
            assert reference["key"].startswith("gl-")
            assert reference["version"] >= 1
            assert reference["guidance_type"] == "samanta_guidance"


def test_simple_inclusive_notice_has_higher_score_and_fewer_findings():
    simple = (
        "STATE COLLEGE GRANT NOTICE\n\n"
        "Who can apply?\n"
        "Students enrolled in a full-time course whose family income is below "
        "Rs. 2,00,000 per year.\n\n"
        "How to apply:\n"
        "1. Visit the official website and create an account.\n"
        "2. Fill in the online form.\n"
        "3. Upload your marksheet and income certificate.\n"
        "4. Submit the form before 15 August 2026.\n\n"
        "You can also call the helpdesk at 1800-000-2222 or visit the college office in "
        "person for help with your application.\n\n"
        "Documents required:\n"
        "- College ID card\n"
        "- Marksheet\n"
        "- Income certificate\n\n"
        "Contact: help@example.gov or 1800-000-2222."
    )
    simple_report = analyze(simple)
    complex_report = analyze(COMPLEX_NOTICE)
    assert simple_report["score"] > complex_report["score"]
    assert len(simple_report["barriers"]) < len(complex_report["barriers"])


def test_unsupported_script_marks_every_check_unavailable_and_issues_no_score():
    hindi = (
        "छात्रों को छात्रवृत्ति के लिए आवेदन करना होगा। आवेदन पत्र विश्वविद्यालय की "
        "वेबसाइट पर उपलब्ध है। अंतिम तिथि 30 जून 2026 है।"
    )
    report = analyze(hindi)
    assert report["score"] is None
    assert report["score_label"] == "Limited assessment"
    assert report["coverage_percent"] == 0.0
    assert report["coverage_status"] == "limited"
    assert report["assessed_checks"] == 0
    assert report["total_checks"] == 12
    assert report["barriers"] == []
    assert len(report["checks"]) == 12
    for check in report["checks"]:
        assert check["status"] == "not_assessed"
        assert check["outcome"] == "unavailable"
    assert "English" in report["summary"]
    assert "not assessed" in report["overall_reasoning"].lower()


def test_short_public_notice_returns_limited_or_partial_without_overstating_pass():
    short = "The library will remain closed on Monday for maintenance. We are sorry for the inconvenience."
    report = analyze(short)
    # A very short informational notice cannot support all twelve checks.
    assert report["coverage_percent"] < 100
    assert report["coverage_status"] in {"limited", "partial"}
    if report["coverage_percent"] < 70:
        assert report["score"] is None
        assert report["score_label"] == "Limited assessment"
    for check in report["checks"]:
        if check["outcome"] == "unavailable":
            assert check["status"] in {"not_assessed", "unable_to_determine"}


def test_informational_date_is_not_misclassified_as_a_deadline():
    text = (
        "LIBRARY CLOSURE AND REOPENING\n\n"
        "The central library will be closed on Monday, 5 January 2026 for maintenance. "
        "Normal opening hours resume on Tuesday. For help, email library@example.gov "
        "or call 1800-000-4444. You can also visit the main desk in person."
    )
    report = analyze(text)
    deadline_check = next(
        check for check in report["checks"] if check["check_id"] == "deadlines"
    )
    assert deadline_check["outcome"] == "unavailable"
    assert not any(
        barrier["check_id"] == "deadlines" for barrier in report["barriers"]
    )


def test_exclusionary_wording_produces_located_finding_with_guidance():
    text = (
        "ADMISSION NOTICE FOR THE WORKSHOP\n\n"
        "This workshop is open to normal applicants and able-bodied students only. "
        "Only men may apply for the technical training programme. Submit the application "
        "form at the office before 20 July 2026. Call 1800-000-3333 for help."
    )
    report = analyze(text)
    finding = next(
        (b for b in report["barriers"] if b["check_id"] == "inclusion_related_barriers"),
        None,
    )
    assert finding is not None
    assert finding["severity"] == "medium"
    assert finding["evidence"]
    assert finding["guideline_references"]
    assert finding["guideline_references"][0]["key"] == "gl-002"


def test_guidelines_endpoint_exposes_twelve_versioned_samanta_entries():
    response = client.get("/api/guidelines")
    assert response.status_code == 200
    guidelines = response.json()
    assert len(guidelines) == 12
    assert {g["key"] for g in guidelines} == {
        f"gl-{index:03d}" for index in range(1, 13)
    }
    for guideline in guidelines:
        assert guideline["version"] >= 1
        assert guideline["guidance_type"] == "samanta_guidance"
        assert guideline["content"]
        assert "WCAG" not in guideline["title"]
