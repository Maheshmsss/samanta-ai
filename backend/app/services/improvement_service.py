"""Deterministic document improvement assistant with fact-preservation checks.

The assistant rewrites only a selected excerpt, reports every change, and
refuses to modify the original uploaded document. It verifies that dates,
numbers, emails, phone numbers, URLs, and currency amounts from the original
excerpt still appear in the suggestion. If preservation cannot be verified, or
the finding describes missing information that requires human authoring, the
suggestion is flagged for human review.
"""
import re
from typing import List, Tuple

from app.ai.deterministic import SIMPLE_REPLACEMENTS
from app.models.analysis import Analysis, Barrier
from app.schemas.analysis import ImprovementResponse

FACT_PATTERNS = [
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    re.compile(r"\bhttps?://[^\s<>\"']+", re.IGNORECASE),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(
        r"\b(?:\d{1,2}(?:st|nd|rd|th)?\s+)?"
        r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
        r"(?:\s+\d{1,2}(?:st|nd|rd|th)?)?(?:,?\s+\d{4})?\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:₹|rs\.?|usd|\$|€|£)\s?\d[\d,]*(?:\.\d+)?\b", re.IGNORECASE),
    re.compile(r"\b\d{1,2}(?::\d{2})?\s?(?:am|pm)\b", re.IGNORECASE),
    re.compile(r"\+?\d[\d\s\-()]{7,}\d"),
]

EXTRA_REPLACEMENTS = {
    "notwithstanding": "despite",
    "in accordance with": "under",
    "at the earliest": "as soon as possible",
    "is required to": "must",
    "are required to": "must",
}


def extract_facts(text: str) -> List[str]:
    """Extract verifiable factual tokens from an excerpt (dates, contacts, amounts, numbers)."""
    facts: List[str] = []
    seen = set()

    def add(value: str) -> None:
        cleaned = re.sub(r"\s+", " ", value.strip())
        key = cleaned.casefold()
        if cleaned and key not in seen:
            seen.add(key)
            facts.append(cleaned)

    for pattern in FACT_PATTERNS:
        for match in pattern.findall(text):
            add(match)
    # Standalone numbers not already captured (for example "2 copies").
    for match in re.findall(r"\b\d+(?:\.\d+)?\b", text):
        add(match)
    return facts


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def facts_preserved(facts: List[str], proposed: str) -> Tuple[bool, List[str]]:
    normalized = _normalize(proposed)
    missing = [fact for fact in facts if _normalize(fact) not in normalized]
    return not missing, missing


def _split_sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def _locate_excerpt(analysis: Analysis, barrier: Barrier) -> Tuple[str, bool]:
    """Return (excerpt, is_missing_information_template)."""
    text = analysis.extracted_text or ""
    evidence = (barrier.evidence or "").strip()
    if evidence:
        normalized_text = _normalize(text)
        needle = _normalize(evidence)
        if needle and needle in normalized_text:
            # Prefer the paragraph or sentence containing this evidence.
            for paragraph in re.split(r"\n\s*\n", text):
                if needle in _normalize(paragraph):
                    return paragraph.strip(), False
            return evidence, False
    sentences = _split_sentences(text)
    if not sentences:
        return text.strip(), True
    # For missing-information findings there is no source sentence: show the
    # opening paragraph as context and append a clearly marked placeholder.
    missing_markers = ("missing", "not clearly", "not stated", "not listed", "not explained", "not explicitly")
    is_missing = any(marker in (barrier.title or "").lower() for marker in missing_markers)
    if is_missing:
        return sentences[0], True
    if barrier.category in {"readability", "language_accessibility"}:
        return max(sentences, key=lambda s: len(s.split())), False
    return sentences[0], False


def _rewrite_excerpt(original: str, barrier: Barrier, is_missing: bool) -> Tuple[str, List[str], bool]:
    improved = original
    changes: List[str] = []
    replacements = {**SIMPLE_REPLACEMENTS, **EXTRA_REPLACEMENTS}
    for phrase, replacement in replacements.items():
        pattern = re.compile(re.escape(phrase), re.IGNORECASE)
        if pattern.search(improved):
            improved = pattern.sub(replacement, improved)
            changes.append(f"Replaced '{phrase}' with '{replacement or 'nothing'}'")

    # Split long sentences at semicolons without dropping any content.
    def split_long(sentence: str) -> str:
        if len(sentence.split()) > 25 and ";" in sentence:
            parts = [p.strip() for p in sentence.split(";") if p.strip()]
            return ". ".join(p[:1].upper() + p[1:] for p in parts) + "."
        return sentence

    sentences = _split_sentences(improved)
    rewritten_sentences = [split_long(s) for s in sentences]
    if rewritten_sentences != sentences:
        improved = " ".join(rewritten_sentences)
        changes.append("Split a long sentence at a semicolon")

    if is_missing:
        addition = (
            f"[Document owner to add: {barrier.title.lower()} - "
            "provide the specific details; this placeholder is not verified content.]"
        )
        improved = (improved.rstrip() + "\n\n" + addition).strip()
        changes.append("Added a clearly marked placeholder for missing information")
        return improved, changes, True

    if not changes:
        changes.append("No safe automatic rewrite was found; review this excerpt manually")
        return original, changes, True

    return re.sub(r"[ \t]+", " ", improved).strip(), changes, False


def build_improvement_suggestion(analysis: Analysis, barrier: Barrier) -> ImprovementResponse:
    excerpt, is_missing = _locate_excerpt(analysis, barrier)
    improved, changes, needs_review = _rewrite_excerpt(excerpt, barrier, is_missing)
    facts = extract_facts(excerpt)
    preserved, missing = facts_preserved(facts, improved)
    if not preserved:
        needs_review = True

    if not preserved:
        message = (
            "Fact preservation could not be verified: "
            + ", ".join(missing)
            + ". Review manually before use."
        )
    elif needs_review:
        message = (
            "The original document is unchanged. This suggestion requires human review before use."
        )
    else:
        message = (
            "All detected facts from the excerpt are preserved. The original document is unchanged; "
            "a human must review and explicitly accept this suggestion."
        )

    return ImprovementResponse(
        finding_id=barrier.finding_id or barrier.id,
        original_text=excerpt,
        improved_text=improved,
        changes=changes,
        preserved_facts=facts,
        fact_preservation_verified=preserved,
        requires_human_review=needs_review,
        message=message,
    )
