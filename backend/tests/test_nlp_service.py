from app.services.nlp_service import compute_text_statistics, detect_structure_signals, readability_label

SIMPLE_TEXT = "Students must upload the required documents on the website before the deadline. Contact us by email if you have questions."

COMPLEX_TEXT = (
    "Applicants shall furnish the requisite documentation through the designated digital "
    "portal within the stipulated period, notwithstanding any prior communications hereinabove "
    "referenced, and failure to comply with the aforementioned stipulations shall result in "
    "disqualification of the application in its entirety without further recourse."
)


def test_readability_statistics_simple_text_is_easier():
    simple_stats = compute_text_statistics(SIMPLE_TEXT)
    complex_stats = compute_text_statistics(COMPLEX_TEXT)
    assert simple_stats.flesch_reading_ease > complex_stats.flesch_reading_ease


def test_readability_label_thresholds():
    assert readability_label(90) == "Easy to read"
    assert readability_label(60) == "Fairly difficult"
    assert readability_label(40) == "Difficult"
    assert readability_label(10) == "Very difficult"


def test_structure_signals_detects_contact_and_deadline():
    signals = detect_structure_signals(SIMPLE_TEXT)
    assert signals.has_contact_info is True
    assert signals.has_deadline_mention is True


def test_structure_signals_detects_missing_list_and_headings():
    signals = detect_structure_signals(COMPLEX_TEXT)
    assert signals.has_bullet_or_numbered_list is False
    assert signals.has_headings is False


def test_word_count_is_positive():
    stats = compute_text_statistics(SIMPLE_TEXT)
    assert stats.word_count > 0
    assert stats.sentence_count > 0
