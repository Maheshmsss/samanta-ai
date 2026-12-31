"""
Deterministic NLP / readability / document-structure checks.

These checks are RULE-BASED and DETERMINISTIC (not AI). They give
Samanta AI a reliable, explainable foundation that does not depend on an
LLM. The AI service layer later adds semantic findings on top of these
objective statistics.

We deliberately keep this simple and dependency-light (textstat + basic
string heuristics) so it is easy for a beginner to understand and extend.
"""
import re
from dataclasses import dataclass
from typing import List, Optional

# NOTE: We compute readability metrics (Flesch Reading Ease / Flesch-Kincaid
# Grade) ourselves with a small, transparent syllable-counting heuristic
# instead of depending on the third-party "textstat" package. This keeps the
# project dependency-light and easy for a beginner to read end-to-end, and
# avoids fragile third-party packaging issues in restricted environments.

VOWELS = "aeiouy"


def _count_syllables_in_word(word: str) -> int:
    """A standard, simple heuristic syllable counter (good enough for
    readability scoring - not linguistically perfect, but consistent)."""
    word = re.sub(r"[^a-z]", "", word.lower())
    if not word:
        return 0
    syllables = 0
    previous_was_vowel = False
    for char in word:
        is_vowel = char in VOWELS
        if is_vowel and not previous_was_vowel:
            syllables += 1
        previous_was_vowel = is_vowel
    if word.endswith("e") and syllables > 1:
        syllables -= 1
    return max(syllables, 1)


DIFFICULT_WORD_SYLLABLE_THRESHOLD = 3
COMMON_SHORT_SUFFIXES = ("ing", "ed", "es", "ly")


@dataclass
class TextStatistics:
    word_count: int
    sentence_count: int
    avg_sentence_length: float
    flesch_reading_ease: float
    flesch_kincaid_grade: float
    difficult_word_ratio: float
    long_sentence_ratio: float  # fraction of sentences > 25 words


@dataclass
class StructureSignals:
    has_headings: bool
    paragraph_count: int
    has_bullet_or_numbered_list: bool
    has_contact_info: bool
    has_deadline_mention: bool
    has_online_only_language: bool
    avg_paragraph_length_words: float
    long_document_dense_block: bool  # true if there's a very long unbroken block of text
    has_step_sequence: bool = False
    has_explicit_deadline: bool = False
    has_eligibility_statement: bool = False
    has_required_documents: bool = False
    has_action_context: bool = False
    has_alternative_access: bool = False
    has_online_reference: bool = False
    has_digital_steps_explained: bool = False


@dataclass
class ScriptSupport:
    is_supported: bool
    latin_letter_ratio: float
    reason: Optional[str] = None


HEADING_PATTERN = re.compile(r"^\s{0,3}(#{1,6}\s|\d+[.)]\s+[A-Z]|[A-Z][A-Z \-]{4,}\s*$)")
LIST_PATTERN = re.compile(r"^\s*([-*•]|\d+[.)])\s+")
CONTACT_PATTERN = re.compile(
    r"("
    r"email|e-mail|phone|contact|helpline|helpdesk|call us|"
    r"@[\w.-]+\.\w+|"
    r"\bcall\b[^.\n]{0,25}\d|"
    r"\+?\d[\d\s\-()]{7,}\d"
    r")",
    re.IGNORECASE,
)
DEADLINE_PATTERN = re.compile(r"(deadline|last date|due date|before \d|within \d+ (day|week|month)s?|stipulated period)", re.IGNORECASE)
ONLINE_ONLY_PATTERN = re.compile(r"(online portal|website only|digital portal|register online|apply online|log ?in to)", re.IGNORECASE)
ONLINE_REFERENCE_PATTERN = re.compile(
    r"(online portal|website|digital portal|register online|apply online|log ?in to|visit .*portal|official portal|online form)",
    re.IGNORECASE,
)
ALT_ACCESS_PATTERN = re.compile(
    r"("
    r"offline|in[- ]person|visit (?:the |your |our )?(?:\w+ ){0,2}office|admin office|"
    r"helpdesk|paper form|by post|phone support|"
    r"do not have internet|without internet|no internet access"
    r")",
    re.IGNORECASE,
)
EXPLICIT_DATE_PATTERN = re.compile(
    r"\b(?:"
    r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
    r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?"
    r"|\d{1,2}(?:st|nd|rd|th)?\s+"
    r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
    r"(?:,?\s+\d{4})?"
    r"|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|\d{4}-\d{2}-\d{2}"
    r")\b",
    re.IGNORECASE,
)
ELIGIBILITY_PATTERN = re.compile(
    r"(eligib\w*|who can apply|who may apply|criteria|qualif\w*|open to|available to)",
    re.IGNORECASE,
)
# Require either a named document type or a "documents required:" list. Generic
# phrases like "submit the documents" or "documents will be listed later" do
# not tell the reader what to bring, so they should not pass this check.
REQUIRED_DOCUMENTS_PATTERN = re.compile(
    r"("
    r"marksheet|mark sheet|transfer certificate|migration certificate|conduct certificate|"
    r"income certificate|caste certificate|birth certificate|disability certificate|"
    r"address proof|age proof|date of birth proof|proof of (?:income|address|identity|age)|"
    r"passport|aadhaar|ration card|voter id|pan card|driving licen[cs]e|"
    r"identity card|id card|college id|student id|bank passbook|bank account details|"
    r"photograph|passport size photo|signature|fee receipt|application form|"
    r"documents?\s+(?:required|needed)\s*[:\-]?\s*\n\s*(?:[-*•]|\d+[.)])"
    r")",
    re.IGNORECASE,
)
ACTION_CONTEXT_PATTERN = re.compile(
    r"(applicant|apply|application|scholarship|admission|enrol|enroll|benefit|scheme|students?|register|submit|form|service|notice)",
    re.IGNORECASE,
)
STEP_SEQUENCE_PATTERN = re.compile(
    r"(?:\b1[.)]\s+\S.*\b2[.)]\s+\S|\bsteps?\s*\d|\bhow to apply\b|\bfollow these steps\b)",
    re.IGNORECASE | re.DOTALL,
)
DIGITAL_STEPS_PATTERN = re.compile(
    r"(click|visit .*website|go to .*website|create an account|log ?in|upload .*portal|select .*option|fill .*online)",
    re.IGNORECASE,
)
INCLUSION_EXCLUSION_PATTERN = re.compile(
    r"(\bable[- ]bodied\b|\bnormal applicants?\b|\bnormal students?\b|\bmust be physically fit\b|"
    r"\bno disabled\b|\bonly men\b|\bonly women\b|\bchairman\b|\bmanpower\b)",
    re.IGNORECASE,
)
FORMAL_MARKERS = (
    "shall",
    "hereby",
    "herein",
    "aforementioned",
    "notwithstanding",
    "pursuant",
    "thereof",
    "deemed",
    "requisite",
    "furnish",
    "stipulated",
    "in accordance with",
    "at the earliest",
)


def detect_script_support(text: str) -> ScriptSupport:
    """Detect whether the text is predominantly Latin-script English.

    Readability formulas and the deterministic pattern checks in this project
    are English-only. For unsupported scripts we return not-assessed instead of
    producing misleading zero-word or low-readability results.
    """
    latin = len(re.findall(r"[A-Za-z]", text))
    letters = len(re.findall(r"[^\W\d_]", text, flags=re.UNICODE))
    if letters == 0:
        return ScriptSupport(False, 0.0, "No analyzable letters were found.")
    ratio = latin / letters
    if ratio < 0.85:
        return ScriptSupport(
            False,
            round(ratio, 3),
            "English/Latin-script analysis only; this document is predominantly in another script.",
        )
    return ScriptSupport(True, round(ratio, 3))


def compute_text_statistics(text: str) -> TextStatistics:
    """
    Compute objective readability statistics using standard, well-known
    formulas (Flesch Reading Ease, Flesch-Kincaid Grade Level), implemented
    directly so the calculation is fully transparent and dependency-light.
    """
    words = [w for w in re.findall(r"[A-Za-z']+", text)]
    word_count = len(words)

    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    sentences = [s for s in sentences if s.strip()]
    sentence_count = max(len(sentences), 1)

    avg_sentence_length = word_count / sentence_count if sentence_count else 0.0

    syllable_counts = [_count_syllables_in_word(w) for w in words]
    total_syllables = sum(syllable_counts)
    avg_syllables_per_word = (total_syllables / word_count) if word_count else 0.0

    # Standard Flesch Reading Ease / Flesch-Kincaid Grade formulas
    flesch_reading_ease = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables_per_word)
    flesch_kincaid_grade = (0.39 * avg_sentence_length) + (11.8 * avg_syllables_per_word) - 15.59

    difficult_words = sum(1 for count in syllable_counts if count >= DIFFICULT_WORD_SYLLABLE_THRESHOLD)
    difficult_word_ratio = difficult_words / word_count if word_count else 0.0

    long_sentences = [s for s in sentences if len(s.split()) > 25]
    long_sentence_ratio = len(long_sentences) / len(sentences) if sentences else 0.0

    return TextStatistics(
        word_count=word_count,
        sentence_count=sentence_count,
        avg_sentence_length=round(avg_sentence_length, 1),
        flesch_reading_ease=round(max(min(flesch_reading_ease, 121.22), -200.0), 1),
        flesch_kincaid_grade=round(max(flesch_kincaid_grade, 0.0), 1),
        difficult_word_ratio=round(difficult_word_ratio, 2),
        long_sentence_ratio=round(long_sentence_ratio, 2),
    )


def detect_structure_signals(text: str) -> StructureSignals:
    """Rule-based structural / instruction-clarity / digital-access heuristics."""
    lines = text.splitlines()
    heading_lines = [line for line in lines if HEADING_PATTERN.match(line.strip())]
    list_lines = [line for line in lines if LIST_PATTERN.match(line)]

    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    paragraph_word_counts = [len(p.split()) for p in paragraphs] or [len(text.split())]
    avg_paragraph_length = sum(paragraph_word_counts) / len(paragraph_word_counts)

    longest_paragraph_words = max(paragraph_word_counts) if paragraph_word_counts else 0

    has_online_reference = bool(ONLINE_REFERENCE_PATTERN.search(text))
    has_alternative_access = bool(ALT_ACCESS_PATTERN.search(text))
    has_online_only = bool(ONLINE_ONLY_PATTERN.search(text)) and not has_alternative_access

    return StructureSignals(
        has_headings=len(heading_lines) > 0,
        paragraph_count=len(paragraphs),
        has_bullet_or_numbered_list=len(list_lines) > 0,
        has_contact_info=bool(CONTACT_PATTERN.search(text)),
        has_deadline_mention=bool(DEADLINE_PATTERN.search(text)),
        has_online_only_language=has_online_only,
        avg_paragraph_length_words=round(avg_paragraph_length, 1),
        long_document_dense_block=longest_paragraph_words > 180,
        has_step_sequence=bool(STEP_SEQUENCE_PATTERN.search(text)),
        has_explicit_deadline=bool(EXPLICIT_DATE_PATTERN.search(text)),
        has_eligibility_statement=bool(ELIGIBILITY_PATTERN.search(text)),
        has_required_documents=bool(REQUIRED_DOCUMENTS_PATTERN.search(text)),
        has_action_context=bool(ACTION_CONTEXT_PATTERN.search(text)),
        has_alternative_access=has_alternative_access,
        has_online_reference=has_online_reference,
        has_digital_steps_explained=bool(DIGITAL_STEPS_PATTERN.search(text)),
    )


def readability_label(flesch_reading_ease: float) -> str:
    """Human-friendly label for a Flesch Reading Ease score."""
    if flesch_reading_ease >= 70:
        return "Easy to read"
    if flesch_reading_ease >= 50:
        return "Fairly difficult"
    if flesch_reading_ease >= 30:
        return "Difficult"
    return "Very difficult"
