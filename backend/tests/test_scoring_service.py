"""Tests for the coverage-gated deterministic scoring engine."""
import pytest

from app.schemas.analysis import BarrierFinding
from app.services import scoring_service


def make_barrier(category="readability", severity="medium", status="observed"):
    return BarrierFinding(
        category=category,
        severity=severity,
        title="Test barrier",
        description="Test description",
        assessment_status=status,
    )


def make_checks(assessed: int, total: int = 12, assessed_outcome: str = "pass"):
    checks = []
    for index in range(total):
        if index < assessed:
            checks.append(
                {
                    "check_id": f"check_{index}",
                    "status": "observed",
                    "outcome": assessed_outcome,
                }
            )
        else:
            checks.append(
                {
                    "check_id": f"check_{index}",
                    "status": "not_assessed",
                    "outcome": "unavailable",
                }
            )
    return checks


def test_below_seventy_percent_coverage_returns_limited_assessment_without_score():
    result = scoring_service.evaluate_score([make_barrier()], make_checks(assessed=8, total=12))
    assert result.score is None
    assert result.score_label == "Limited assessment"
    assert result.coverage_percent == 66.7
    assert result.assessed_checks == 8
    assert result.total_checks == 12
    assert result.coverage_status == "limited"


def test_exactly_seventy_percent_coverage_issues_partial_score_capped_below_100():
    result = scoring_service.evaluate_score([], make_checks(assessed=7, total=10))
    assert result.coverage_percent == 70.0
    assert result.coverage_status == "partial"
    # A perfect 100 is only possible at complete coverage.
    assert result.score == 99
    assert result.score_label == "Good Accessibility"


def test_complete_coverage_with_no_findings_scores_100():
    result = scoring_service.evaluate_score([], make_checks(assessed=12, total=12))
    assert result.score == 100
    assert result.coverage_status == "complete"
    assert result.coverage_percent == 100.0


def test_unavailable_checks_do_not_count_as_assessed():
    checks = make_checks(assessed=12, total=12)
    checks[0] = {
        "check_id": "check_0",
        "status": "unable_to_determine",
        "outcome": "unavailable",
    }
    result = scoring_service.evaluate_score([], checks)
    assert result.assessed_checks == 11
    assert result.coverage_percent == 91.7
    assert result.coverage_status == "partial"
    assert result.score == 99


def test_only_worst_severity_per_category_deducts():
    barriers = [
        make_barrier(category="readability", severity="high"),
        make_barrier(category="readability", severity="low"),
        make_barrier(category="information_completeness", severity="medium"),
        make_barrier(category="digital_accessibility", severity="low"),
    ]
    # 100 - 20 (readability high) - 10 (info medium) - 5 (digital low) = 65
    assert scoring_service.calculate_score(barriers) == 65


def test_not_assessed_findings_do_not_deduct():
    barriers = [
        make_barrier(category="readability", severity="high", status="not_assessed"),
        make_barrier(category="digital_accessibility", severity="high", status="unable_to_determine"),
    ]
    assert scoring_service.calculate_score(barriers) == 100


@pytest.mark.parametrize(
    "score,expected_label",
    [
        (100, "Good Accessibility"),
        (85, "Good Accessibility"),
        (84, "Fair - Some Improvements Needed"),
        (65, "Fair - Some Improvements Needed"),
        (64, "Needs Improvement"),
        (40, "Needs Improvement"),
        (39, "Significant Barriers Found"),
        (0, "Significant Barriers Found"),
    ],
)
def test_score_labels(score, expected_label):
    assert scoring_service.score_label(score) == expected_label


def test_evaluate_score_never_returns_negative_or_above_100():
    barriers = [
        make_barrier(category=category, severity="high")
        for category in scoring_service.DEDUCTIONS
    ]
    result = scoring_service.evaluate_score(barriers, make_checks(12, 12))
    assert result.score == 0
    assert result.coverage_status == "complete"


def test_empty_check_list_is_limited():
    result = scoring_service.evaluate_score([], [])
    assert result.score is None
    assert result.coverage_percent == 0.0
    assert result.coverage_status == "limited"
