from app.schemas.analysis import BarrierFinding
from app.services.scoring_service import calculate_score, score_label


def make_barrier(category, severity):
    return BarrierFinding(
        category=category,
        severity=severity,
        title="test",
        description="test description",
    )


def test_score_with_no_barriers_is_100():
    assert calculate_score([]) == 100


def test_score_deducts_for_single_high_readability_barrier():
    barriers = [make_barrier("readability", "high")]
    assert calculate_score(barriers) == 80


def test_score_only_counts_worst_severity_per_category():
    barriers = [
        make_barrier("readability", "low"),
        make_barrier("readability", "high"),
    ]
    # Only the "high" (worse) severity should count, not both stacked
    assert calculate_score(barriers) == 80


def test_score_never_goes_below_zero():
    barriers = [
        make_barrier("language_accessibility", "high"),
        make_barrier("readability", "high"),
        make_barrier("instruction_clarity", "high"),
        make_barrier("visual_document_accessibility", "high"),
        make_barrier("digital_accessibility", "high"),
        make_barrier("information_completeness", "high"),
    ]
    score = calculate_score(barriers)
    assert 0 <= score <= 100


def test_score_label_boundaries():
    assert score_label(100) == "Good Accessibility"
    assert score_label(70) == "Fair - Some Improvements Needed"
    assert score_label(50) == "Needs Improvement"
    assert score_label(10) == "Significant Barriers Found"
