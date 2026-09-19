"""
Explainable accessibility scoring engine.

IMPORTANT DESIGN DECISION:
The score is ALWAYS calculated here in plain Python from the structured
barrier list - never by the AI/LLM itself. This keeps the score
explainable, reproducible, and independent of any single AI provider.

Scoring rule (as specified in the project brief):
  Start at 100 points.
  Deduct points per barrier category based on severity.
  Clamp the final score between 0 and 100.
"""
from typing import List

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


def calculate_score(barriers: List[BarrierFinding]) -> int:
    """
    Calculate the final accessibility score from a list of barrier findings.
    Only the WORST severity per category counts, so multiple findings in the
    same category don't unfairly stack deductions.
    """
    worst_severity_per_category = {}
    severity_rank = {"low": 1, "medium": 2, "high": 3}

    for barrier in barriers:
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
