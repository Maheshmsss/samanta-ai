"""
Explainable accessibility scoring engine.

The score is ALWAYS calculated here in plain Python from structured findings
and registered-check coverage — never by an LLM. Coverage is reported
separately and gates whether a numeric score is shown at all:

  - Coverage < 70%: no numeric score, label is "Limited assessment".
  - Coverage 70-<100%: a score may be shown, but 100/100 requires 100% coverage.
  - Only assessed findings (observed/inferred) can deduct points.
  - Self-reported model confidence never affects deductions.
"""
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

from app.schemas.analysis import BarrierFinding

# Points deducted per category + severity.
DEDUCTIONS = {
    "language_accessibility": {"low": 5, "medium": 10, "high": 20},
    "readability": {"low": 5, "medium": 10, "high": 20},
    "instruction_clarity": {"low": 5, "medium": 10, "high": 20},
    "visual_document_accessibility": {"low": 5, "medium": 10, "high": 15},
    "digital_accessibility": {"low": 5, "medium": 10, "high": 15},
    "information_completeness": {"low": 5, "medium": 10, "high": 15},
}

STARTING_SCORE = 100
MIN_SCORE = 0
MAX_SCORE = 100
COVERAGE_THRESHOLD_PERCENT = 70.0


@dataclass
class ScoreResult:
    score: Optional[int]
    score_label: str
    coverage_percent: float
    assessed_checks: int
    total_checks: int
    coverage_status: str


def calculate_score(barriers: List[BarrierFinding]) -> int:
    """
    Calculate the deterministic accessibility score from a list of findings.
    Only the WORST severity per category counts, so multiple findings in the
    same category don't unfairly stack deductions.
    """
    worst_severity_per_category = {}
    severity_rank = {"low": 1, "medium": 2, "high": 3}

    for barrier in barriers:
        status = getattr(barrier, "assessment_status", "inferred")
        status_value = status if isinstance(status, str) else status.value
        if status_value in {"not_assessed", "unable_to_determine"}:
            continue
        category = barrier.category if isinstance(barrier.category, str) else barrier.category.value
        severity = barrier.severity if isinstance(barrier.severity, str) else barrier.severity.value
        current = worst_severity_per_category.get(category)
        if current is None or severity_rank[severity] > severity_rank[current]:
            worst_severity_per_category[category] = severity

    score = STARTING_SCORE
    for category, severity in worst_severity_per_category.items():
        deduction = DEDUCTIONS.get(category, {}).get(severity, 0)
        score -= deduction

    return max(MIN_SCORE, min(MAX_SCORE, score))


def score_label(score: int) -> str:
    """Human-friendly interpretation of the numeric score."""
    if score >= 85:
        return "Good Accessibility"
    if score >= 65:
        return "Fair - Some Improvements Needed"
    if score >= 40:
        return "Needs Improvement"
    return "Significant Barriers Found"


def evaluate_score(barriers: List[BarrierFinding], checks: Iterable[Dict[str, Any]]) -> ScoreResult:
    """Combine findings and registered-check coverage into a guarded result."""
    check_list = list(checks)
    total = len(check_list)
    assessed = sum(
        1
        for c in check_list
        if c.get("status") not in {"not_assessed", "unable_to_determine"}
        and c.get("outcome") != "unavailable"
    )
    coverage = round((assessed / total) * 100, 1) if total else 0.0

    if coverage < COVERAGE_THRESHOLD_PERCENT:
        return ScoreResult(
            score=None,
            score_label="Limited assessment",
            coverage_percent=coverage,
            assessed_checks=assessed,
            total_checks=total,
            coverage_status="limited",
        )

    numeric = calculate_score(barriers if isinstance(barriers, list) else list(barriers))
    if numeric >= MAX_SCORE and coverage < 100.0:
        numeric = MAX_SCORE - 1
    status = "complete" if coverage >= 100.0 else "partial"
    return ScoreResult(
        score=numeric,
        score_label=score_label(numeric),
        coverage_percent=coverage,
        assessed_checks=assessed,
        total_checks=total,
        coverage_status=status,
    )
