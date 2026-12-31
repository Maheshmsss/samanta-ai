"""Deterministic, offline accessibility analysis.

This is the preserved rule-based engine from v0.1, expanded into twelve
registered checks with explicit assessment statuses and guideline citations.
It never calls an external service and is always safe to use as a fallback.
"""
import re
from typing import Dict, List, Optional, Tuple

from app.schemas.analysis import (
    AIAnalysisOutput,
    AssessmentStatus,
    BarrierCategory,
    BarrierFinding,
    EvidenceStrength,
    Severity,
    SimplificationSuggestion,
)
from app.services import nlp_service, rag_service

DETECTION_METHOD = "deterministic_rule"
TOTAL_CHECKS = 12

CHECK_GUIDELINE_MAP = {
    "readability_complexity": ["gl-003", "gl-004"],
    "language_clarity": ["gl-002"],
    "heading_document_structure": ["gl-007", "gl-008"],
    "lists_and_instructions": ["gl-005"],
    "eligibility_requirements": ["gl-012"],
    "required_documents": ["gl-006"],
    "deadlines": ["gl-006"],
    "contact_information": ["gl-011"],
    "application_steps": ["gl-005"],
    "alternative_access_methods": ["gl-009"],
    "digital_accessibility_indicators": ["gl-010", "gl-009"],
    "inclusion_related_barriers": ["gl-002"],
}

CHECK_LABELS = {
    "readability_complexity": "Readability complexity",
    "language_clarity": "Language clarity",
    "heading_document_structure": "Headings and document structure",
    "lists_and_instructions": "Lists and instructions",
    "eligibility_requirements": "Eligibility requirements",
    "required_documents": "Required documents",
    "deadlines": "Deadlines",
    "contact_information": "Contact information",
    "application_steps": "Application steps",
    "alternative_access_methods": "Alternative access methods",
    "digital_accessibility_indicators": "Digital accessibility indicators",
    "inclusion_related_barriers": "Inclusion-related barriers",
}

SIMPLE_REPLACEMENTS = {
    "shall": "must",
    "requisite": "required",
    "furnish": "provide",
    "aforementioned": "mentioned",
    "stipulated period": "deadline",
    "designated digital portal": "official website",
    "utilize": "use",
    "hereby": "",
    "in the event that": "if",
    "prior to": "before",
    "subsequent to": "after",
    "commence": "start",
    "terminate": "end",
}


def _valid_citations(db, check_id: str) -> List[str]:
    mapped = CHECK_GUIDELINE_MAP.get(check_id, [])
    if db is None:
        return []
    return rag_service.validate_guideline_references(db, mapped)


def _check(
    check_id: str,
    category: BarrierCategory,
    status: AssessmentStatus,
    outcome: str,
    detail: str,
) -> Dict[str, str]:
    return {
        "check_id": check_id,
        "category": category.value,
        "label": CHECK_LABELS[check_id],
        "status": status.value,
        "outcome": outcome,
        "detail": detail,
    }


def _finding(
    db,
    check_id: str,
    category: BarrierCategory,
    severity: Severity,
    title: str,
    description: str,
    evidence: Optional[str],
    recommendation: str,
    *,
    status: AssessmentStatus,
    strength: EvidenceStrength,
    location: str = "document-wide",
) -> BarrierFinding:
    return BarrierFinding(
        category=category,
        severity=severity,
        title=title,
        description=description,
        evidence=evidence,
        recommendation=recommendation,
        check_id=check_id,
        location=location,
        detection_method=DETECTION_METHOD,
        evidence_strength=strength,
        assessment_status=status,
        guideline_references=_valid_citations(db, check_id),
    )


def _unavailable_checks(reason: str) -> List[Dict[str, str]]:
    checks = []
    for check_id, category in _CHECK_CATEGORIES.items():
        checks.append(
            _check(
                check_id,
                category,
                AssessmentStatus.not_assessed,
                "unavailable",
                reason,
            )
        )
    return checks


_CHECK_CATEGORIES: Dict[str, BarrierCategory] = {
    "readability_complexity": BarrierCategory.readability,
    "language_clarity": BarrierCategory.language_accessibility,
    "heading_document_structure": BarrierCategory.visual_document_accessibility,
    "lists_and_instructions": BarrierCategory.instruction_clarity,
    "eligibility_requirements": BarrierCategory.information_completeness,
    "required_documents": BarrierCategory.instruction_clarity,
    "deadlines": BarrierCategory.instruction_clarity,
    "contact_information": BarrierCategory.information_completeness,
    "application_steps": BarrierCategory.instruction_clarity,
    "alternative_access_methods": BarrierCategory.digital_accessibility,
    "digital_accessibility_indicators": BarrierCategory.digital_accessibility,
    "inclusion_related_barriers": BarrierCategory.language_accessibility,
}


def _line_number(text: str, needle: str) -> str:
    lower_needle = needle.lower()
    for index, line in enumerate(text.splitlines(), start=1):
        if lower_needle in line.lower():
            return f"line {index}"
    return "document-wide"


def _build_summary(text: str, stats: nlp_service.TextStatistics) -> str:
    snippet = " ".join(text.split()[:25])
    if stats.word_count > 25:
        return (
            f"This document contains about {stats.word_count} English words. "
            f"It begins: \"{snippet}...\""
        )
    return f"This document contains about {stats.word_count} English words."


def generate_simplification_suggestions(text: str, max_suggestions: int = 3) -> List[SimplificationSuggestion]:
    """Transparent rule-based simplifier (deterministic, no paraphrase claims)."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    suggestions: List[SimplificationSuggestion] = []
    for sentence in sentences:
        lower = sentence.lower()
        if any(phrase in lower for phrase in SIMPLE_REPLACEMENTS):
            simplified = sentence
            for phrase, replacement in SIMPLE_REPLACEMENTS.items():
                simplified = re.sub(phrase, replacement, simplified, flags=re.IGNORECASE)
            simplified = " ".join(simplified.split())
            if simplified.strip().lower() != sentence.strip().lower():
                suggestions.append(
                    SimplificationSuggestion(original=sentence.strip(), simplified=simplified.strip())
                )
        if len(suggestions) >= max_suggestions:
            break
    return suggestions


def analyze_deterministically(text: str, db) -> Tuple[AIAnalysisOutput, List[Dict[str, str]]]:
    """Run all deterministic checks and return (output, check results)."""
    script = nlp_service.detect_script_support(text)
    checks: List[Dict[str, str]] = []
    barriers: List[BarrierFinding] = []
    missing_information: List[str] = []

    if not script.is_supported:
        checks = _unavailable_checks(script.reason or "Unsupported script or language.")
        stats = nlp_service.compute_text_statistics(text)
        output = AIAnalysisOutput(
            document_summary=(
                "This document could not be assessed by the English-only deterministic checks. "
                f"{script.reason}"
            ),
            barriers=[],
            missing_information=[
                "Readability, structure, and content-completeness checks were not assessed because this document is not predominantly English/Latin script."
            ],
            simplification_suggestions=[],
            overall_reasoning=(
                "Assessment coverage is 0% because English-only checks were not applied to this "
                "script, so all checks are marked not assessed. No score or pass conclusion is "
                "issued (DEMO MODE - no external AI model was called)."
            ),
            confidence=None,
        )
        return output, checks

    stats = nlp_service.compute_text_statistics(text)
    structure = nlp_service.detect_structure_signals(text)
    action_context = structure.has_action_context

    # 1. Readability -------------------------------------------------------
    if stats.word_count < 20:
        checks.append(
            _check(
                "readability_complexity",
                BarrierCategory.readability,
                AssessmentStatus.unable_to_determine,
                "unavailable",
                "Not enough English words for a stable readability estimate (need at least 20).",
            )
        )
    elif stats.flesch_reading_ease < 30 or stats.difficult_word_ratio > 0.22:
        checks.append(
            _check(
                "readability_complexity",
                BarrierCategory.readability,
                AssessmentStatus.observed,
                "barrier",
                f"Flesch Reading Ease {stats.flesch_reading_ease}; difficult-word ratio {stats.difficult_word_ratio}.",
            )
        )
        barriers.append(
            _finding(
                db,
                "readability_complexity",
                BarrierCategory.readability,
                Severity.high,
                "Complex vocabulary and sentence structure",
                (
                    f"The document has a Flesch Reading Ease score of {stats.flesch_reading_ease} "
                    f"({nlp_service.readability_label(stats.flesch_reading_ease)}) and roughly "
                    f"{int(stats.difficult_word_ratio * 100)}% difficult words. This reading level "
                    "may be hard for many readers, including students and non-native English speakers."
                ),
                (
                    f"Average sentence length: {stats.avg_sentence_length} words. "
                    f"{int(stats.long_sentence_ratio * 100)}% of sentences exceed 25 words."
                ),
                "Rewrite long, complex sentences using shorter, everyday words.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.strong,
            )
        )
    elif stats.flesch_reading_ease < 50 or stats.difficult_word_ratio > 0.15:
        checks.append(
            _check(
                "readability_complexity",
                BarrierCategory.readability,
                AssessmentStatus.observed,
                "barrier",
                f"Flesch Reading Ease {stats.flesch_reading_ease}.",
            )
        )
        barriers.append(
            _finding(
                db,
                "readability_complexity",
                BarrierCategory.readability,
                Severity.medium,
                "Moderately complex vocabulary and sentence structure",
                (
                    f"Flesch Reading Ease is {stats.flesch_reading_ease} "
                    f"({nlp_service.readability_label(stats.flesch_reading_ease)}), which may be "
                    "difficult for some readers."
                ),
                f"Average sentence length: {stats.avg_sentence_length} words.",
                "Rewrite long sentences and replace difficult words with everyday alternatives.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.strong,
            )
        )
    elif stats.flesch_reading_ease < 65:
        checks.append(
            _check(
                "readability_complexity",
                BarrierCategory.readability,
                AssessmentStatus.observed,
                "barrier",
                f"Flesch Reading Ease {stats.flesch_reading_ease}.",
            )
        )
        barriers.append(
            _finding(
                db,
                "readability_complexity",
                BarrierCategory.readability,
                Severity.low,
                "Readability could be improved",
                (
                    f"Flesch Reading Ease is {stats.flesch_reading_ease} "
                    f"({nlp_service.readability_label(stats.flesch_reading_ease)})."
                ),
                f"Average sentence length: {stats.avg_sentence_length} words.",
                "Use shorter sentences and plainer words where possible.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.strong,
            )
        )
    else:
        checks.append(
            _check(
                "readability_complexity",
                BarrierCategory.readability,
                AssessmentStatus.observed,
                "pass",
                f"Flesch Reading Ease {stats.flesch_reading_ease} ({nlp_service.readability_label(stats.flesch_reading_ease)}).",
            )
        )

    # 2. Language clarity / formal register --------------------------------
    formal_hits = sum(text.lower().count(marker) for marker in nlp_service.FORMAL_MARKERS)
    if formal_hits >= 3:
        checks.append(
            _check(
                "language_clarity",
                BarrierCategory.language_accessibility,
                AssessmentStatus.observed,
                "barrier",
                f"{formal_hits} formal/legal marker(s) detected.",
            )
        )
        barriers.append(
            _finding(
                db,
                "language_clarity",
                BarrierCategory.language_accessibility,
                Severity.high,
                "Formal/legal language may need translation or simplification",
                (
                    "The document relies on formal, legalistic English. There is no indication "
                    "that a regional-language version or simplified summary is offered, which may "
                    "exclude readers who are more comfortable in a regional language."
                ),
                f"Detected {formal_hits} instance(s) of formal/legal terms (e.g. 'shall', 'requisite', 'stipulated').",
                "Provide a plain-language summary and, where possible, a regional-language version.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.strong,
            )
        )
    elif formal_hits >= 1:
        checks.append(
            _check(
                "language_clarity",
                BarrierCategory.language_accessibility,
                AssessmentStatus.observed,
                "barrier",
                f"{formal_hits} formal/legal marker(s) detected.",
            )
        )
        barriers.append(
            _finding(
                db,
                "language_clarity",
                BarrierCategory.language_accessibility,
                Severity.medium,
                "Formal/legal phrasing detected",
                "The document uses formal or legalistic wording that may be harder to understand.",
                f"Detected {formal_hits} instance(s) of formal/legal terms.",
                "Replace formal terms with everyday words and explain necessary legal terms.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.strong,
            )
        )
    else:
        checks.append(
            _check(
                "language_clarity",
                BarrierCategory.language_accessibility,
                AssessmentStatus.observed,
                "pass",
                "No formal/legal marker words were detected.",
            )
        )

    # 3. Headings and document structure -----------------------------------
    if not structure.has_headings or structure.long_document_dense_block:
        visual_issues = int(not structure.has_headings) + int(structure.long_document_dense_block)
        severity = Severity.high if visual_issues >= 2 else Severity.medium
        checks.append(
            _check(
                "heading_document_structure",
                BarrierCategory.visual_document_accessibility,
                AssessmentStatus.observed,
                "barrier",
                f"Headings detected: {structure.has_headings}; dense block: {structure.long_document_dense_block}.",
            )
        )
        barriers.append(
            _finding(
                db,
                "heading_document_structure",
                BarrierCategory.visual_document_accessibility,
                severity,
                "Poor document structure",
                (
                    "The document lacks clear section headings and/or contains very large blocks "
                    "of unbroken text, which can be difficult to scan, including for people using "
                    "screen readers or with cognitive or visual difficulties."
                ),
                (
                    f"Headings detected: {structure.has_headings}. "
                    f"Longest paragraph is dense: {structure.long_document_dense_block}."
                ),
                "Break the document into short sections with clear headings and shorter paragraphs.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.strong,
            )
        )
    else:
        checks.append(
            _check(
                "heading_document_structure",
                BarrierCategory.visual_document_accessibility,
                AssessmentStatus.observed,
                "pass",
                "Headings detected and no very long unbroken paragraph detected.",
            )
        )

    # 4. Lists and instructions --------------------------------------------
    has_list = structure.has_bullet_or_numbered_list or structure.has_step_sequence
    if has_list:
        checks.append(
            _check(
                "lists_and_instructions",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.observed,
                "pass",
                "A list or step sequence was detected.",
            )
        )
    elif action_context:
        checks.append(
            _check(
                "lists_and_instructions",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.inferred,
                "barrier",
                "No numbered/bulleted list detected in an action-oriented document.",
            )
        )
        barriers.append(
            _finding(
                db,
                "lists_and_instructions",
                BarrierCategory.instruction_clarity,
                Severity.medium,
                "Instructions are not presented as a list",
                (
                    "The document appears to require action but does not present steps as a "
                    "numbered or bulleted list, which makes the sequence harder to follow."
                ),
                "No numbered/bulleted step list detected.",
                "Add a short numbered list of concrete steps.",
                status=AssessmentStatus.inferred,
                strength=EvidenceStrength.moderate,
            )
        )
    else:
        checks.append(
            _check(
                "lists_and_instructions",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.unable_to_determine,
                "unavailable",
                "No action-oriented context was detected to assess instruction lists.",
            )
        )

    # 5. Eligibility requirements ------------------------------------------
    if structure.has_eligibility_statement:
        checks.append(
            _check(
                "eligibility_requirements",
                BarrierCategory.information_completeness,
                AssessmentStatus.observed,
                "pass",
                "Eligibility/who-can-apply language detected.",
            )
        )
    elif action_context:
        checks.append(
            _check(
                "eligibility_requirements",
                BarrierCategory.information_completeness,
                AssessmentStatus.inferred,
                "barrier",
                "Action-oriented document has no eligibility statement pattern.",
            )
        )
        missing_information.append("Who is eligible to apply was not clearly stated.")
        barriers.append(
            _finding(
                db,
                "eligibility_requirements",
                BarrierCategory.information_completeness,
                Severity.medium,
                "Eligibility requirements are not clearly stated",
                "The document asks the reader to act but does not clearly explain who is eligible.",
                "No eligibility/who-can-apply statement detected.",
                "State who can apply in plain language near the top of the document.",
                status=AssessmentStatus.inferred,
                strength=EvidenceStrength.moderate,
            )
        )
    else:
        checks.append(
            _check(
                "eligibility_requirements",
                BarrierCategory.information_completeness,
                AssessmentStatus.unable_to_determine,
                "unavailable",
                "Could not determine whether eligibility information is required for this text.",
            )
        )

    # 6. Required documents ------------------------------------------------
    if structure.has_required_documents:
        checks.append(
            _check(
                "required_documents",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.observed,
                "pass",
                "Document-related terms detected.",
            )
        )
    elif action_context:
        checks.append(
            _check(
                "required_documents",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.inferred,
                "barrier",
                "No required-documents pattern detected in an action-oriented document.",
            )
        )
        missing_information.append("The documents or information required were not clearly listed.")
        barriers.append(
            _finding(
                db,
                "required_documents",
                BarrierCategory.instruction_clarity,
                Severity.medium,
                "Required documents are not clearly listed",
                "The document does not say which documents or details the reader must provide.",
                "No required-documents pattern detected.",
                "List each required document explicitly, for example in a checklist.",
                status=AssessmentStatus.inferred,
                strength=EvidenceStrength.moderate,
            )
        )
    else:
        checks.append(
            _check(
                "required_documents",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.unable_to_determine,
                "unavailable",
                "No action-oriented context was detected to assess required documents.",
            )
        )

    # 7. Deadlines ---------------------------------------------------------
    if structure.has_deadline_mention and structure.has_explicit_deadline:
        checks.append(
            _check(
                "deadlines",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.observed,
                "pass",
                "An explicit deadline date was detected.",
            )
        )
    elif structure.has_deadline_mention:
        checks.append(
            _check(
                "deadlines",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.observed,
                "barrier",
                "Deadline wording is present but no explicit calendar date was detected.",
            )
        )
        missing_information.append("No explicit deadline date was found.")
        barriers.append(
            _finding(
                db,
                "deadlines",
                BarrierCategory.instruction_clarity,
                Severity.medium,
                "Deadline is vague rather than a clear date",
                (
                    "The document mentions a deadline or stipulated period but does not state an "
                    "explicit calendar date, so readers may not know exactly when to act."
                ),
                "Deadline wording detected without an explicit date.",
                "State the exact deadline date, not only a relative or stipulated period.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.moderate,
            )
        )
    elif action_context and structure.has_explicit_deadline:
        checks.append(
            _check(
                "deadlines",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.observed,
                "pass",
                "An explicit calendar date was detected in an action-oriented document.",
            )
        )
    elif action_context:
        checks.append(
            _check(
                "deadlines",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.inferred,
                "barrier",
                "No clear deadline detected in an action-oriented document.",
            )
        )
        missing_information.append("A clear deadline or last date was not found.")
        barriers.append(
            _finding(
                db,
                "deadlines",
                BarrierCategory.instruction_clarity,
                Severity.medium,
                "Deadline is not clearly stated",
                "The document appears to require action but does not give a clear deadline.",
                "No explicit deadline pattern detected.",
                "State the exact deadline date and time where relevant.",
                status=AssessmentStatus.inferred,
                strength=EvidenceStrength.moderate,
            )
        )
    else:
        checks.append(
            _check(
                "deadlines",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.unable_to_determine,
                "unavailable",
                "No action-oriented context was detected to assess deadlines.",
            )
        )

    # 8. Contact information -----------------------------------------------
    if structure.has_contact_info:
        checks.append(
            _check(
                "contact_information",
                BarrierCategory.information_completeness,
                AssessmentStatus.observed,
                "pass",
                "Contact pattern detected.",
            )
        )
    else:
        checks.append(
            _check(
                "contact_information",
                BarrierCategory.information_completeness,
                AssessmentStatus.observed,
                "barrier",
                "No contact pattern detected in the text.",
            )
        )
        missing_information.append("No contact information (phone/email) was found.")
        barriers.append(
            _finding(
                db,
                "contact_information",
                BarrierCategory.information_completeness,
                Severity.medium,
                "Missing contact information",
                "The document does not appear to include a phone number, email, or other way to ask questions.",
                "No contact pattern detected in the text.",
                "Add a contact phone number or email for questions.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.moderate,
            )
        )

    # 9. Application steps -------------------------------------------------
    if has_list:
        checks.append(
            _check(
                "application_steps",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.observed,
                "pass",
                "A list or step sequence was detected for instructions.",
            )
        )
    elif action_context:
        checks.append(
            _check(
                "application_steps",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.inferred,
                "barrier",
                "No explicit step-by-step guidance detected.",
            )
        )
        barriers.append(
            _finding(
                db,
                "application_steps",
                BarrierCategory.instruction_clarity,
                Severity.low,
                "Application steps are not explicitly explained",
                "The document requires action but does not clearly explain the steps to complete it.",
                "No numbered steps or 'how to apply' guidance detected.",
                "Explain the application steps in order using short numbered actions.",
                status=AssessmentStatus.inferred,
                strength=EvidenceStrength.moderate,
            )
        )
    else:
        checks.append(
            _check(
                "application_steps",
                BarrierCategory.instruction_clarity,
                AssessmentStatus.unable_to_determine,
                "unavailable",
                "No action-oriented context was detected to assess application steps.",
            )
        )

    # 10. Alternative access methods ---------------------------------------
    if structure.has_online_only_language:
        checks.append(
            _check(
                "alternative_access_methods",
                BarrierCategory.digital_accessibility,
                AssessmentStatus.observed,
                "barrier",
                "Online-only language detected without an offline or assisted alternative.",
            )
        )
        barriers.append(
            _finding(
                db,
                "alternative_access_methods",
                BarrierCategory.digital_accessibility,
                Severity.medium,
                "Depends on an online portal with no alternative mentioned",
                (
                    "The document requires applicants to use an online portal or website, but does "
                    "not mention any offline or assisted alternative for people with limited digital "
                    "access or skills."
                ),
                "Online-only language detected (e.g. 'digital portal', 'apply online') without an offline alternative.",
                "Mention an alternative option such as a helpdesk, phone number, or in-person assistance.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.moderate,
            )
        )
    elif structure.has_alternative_access:
        checks.append(
            _check(
                "alternative_access_methods",
                BarrierCategory.digital_accessibility,
                AssessmentStatus.observed,
                "pass",
                "An offline or assisted alternative was detected.",
            )
        )
    elif structure.has_online_reference:
        checks.append(
            _check(
                "alternative_access_methods",
                BarrierCategory.digital_accessibility,
                AssessmentStatus.inferred,
                "barrier",
                "Online reference detected without a clear offline or assisted alternative.",
            )
        )
        barriers.append(
            _finding(
                db,
                "alternative_access_methods",
                BarrierCategory.digital_accessibility,
                Severity.low,
                "Online option has no stated alternative",
                "The document points readers to an online resource without saying how to get help offline.",
                "Online reference detected; no offline/in-person/helpdesk pattern found.",
                "Add a phone, helpdesk, or in-person alternative for people who cannot use the online option.",
                status=AssessmentStatus.inferred,
                strength=EvidenceStrength.moderate,
            )
        )
    else:
        checks.append(
            _check(
                "alternative_access_methods",
                BarrierCategory.digital_accessibility,
                AssessmentStatus.observed,
                "pass",
                "No online-only requirement was detected.",
            )
        )

    # 11. Digital accessibility indicators ---------------------------------
    if not structure.has_online_reference:
        checks.append(
            _check(
                "digital_accessibility_indicators",
                BarrierCategory.digital_accessibility,
                AssessmentStatus.observed,
                "pass",
                "No online/digital access requirement was detected.",
            )
        )
    elif structure.has_digital_steps_explained:
        checks.append(
            _check(
                "digital_accessibility_indicators",
                BarrierCategory.digital_accessibility,
                AssessmentStatus.observed,
                "pass",
                "Digital task guidance/instructions detected.",
            )
        )
    else:
        checks.append(
            _check(
                "digital_accessibility_indicators",
                BarrierCategory.digital_accessibility,
                AssessmentStatus.inferred,
                "barrier",
                "Online reference detected without plain-language digital steps.",
            )
        )
        barriers.append(
            _finding(
                db,
                "digital_accessibility_indicators",
                BarrierCategory.digital_accessibility,
                Severity.low,
                "Digital steps are not explained in plain language",
                "The document refers to an online process but does not briefly explain how to complete it.",
                "Online reference detected; no click/visit/create-account style guidance found.",
                "Briefly explain the online steps in plain language.",
                status=AssessmentStatus.inferred,
                strength=EvidenceStrength.moderate,
            )
        )

    # 12. Inclusion-related barriers ---------------------------------------
    inclusion_match = nlp_service.INCLUSION_EXCLUSION_PATTERN.search(text)
    if inclusion_match:
        matched = inclusion_match.group(0)
        location = _line_number(text, matched)
        checks.append(
            _check(
                "inclusion_related_barriers",
                BarrierCategory.language_accessibility,
                AssessmentStatus.observed,
                "barrier",
                f"Potentially exclusionary phrase detected: '{matched}'.",
            )
        )
        barriers.append(
            _finding(
                db,
                "inclusion_related_barriers",
                BarrierCategory.language_accessibility,
                Severity.medium,
                "Potentially exclusionary wording detected",
                (
                    "A phrase associated with exclusionary or non-inclusive wording was detected. "
                    "Review it in context to confirm whether it unnecessarily excludes readers."
                ),
                f"Matched phrase: '{matched}'.",
                "Use inclusive, person-first language and state requirements only where they are genuinely necessary.",
                status=AssessmentStatus.observed,
                strength=EvidenceStrength.moderate,
                location=location,
            )
        )
    else:
        checks.append(
            _check(
                "inclusion_related_barriers",
                BarrierCategory.language_accessibility,
                AssessmentStatus.observed,
                "pass",
                "No pattern from the exclusionary-language screen matched.",
            )
        )

    # --- Simplification suggestions ---------------------------------------
    simplification_suggestions = generate_simplification_suggestions(text)

    # --- Reasoning / summary ----------------------------------------------
    guidance_lines = 0
    if db is not None:
        categories = list(dict.fromkeys(c.value for c in _CHECK_CATEGORIES.values()))
        guidance = rag_service.build_guidance_context(db, categories)
        guidance_lines = len([line for line in guidance.splitlines() if line.strip()])

    if barriers:
        top = sorted(
            barriers,
            key=lambda b: {"high": 3, "medium": 2, "low": 1}[b.severity.value],
            reverse=True,
        )[:2]
        reasoning = (
            "This assessment is based on deterministic readability statistics and document "
            "structure checks (DEMO MODE - no external AI model was called). "
            f"The most significant issues found were: {', '.join(b.title.lower() for b in top)}."
        )
    else:
        reasoning = (
            "This assessment is based on deterministic readability statistics and document "
            "structure checks (DEMO MODE - no external AI model was called). "
            "No major accessibility barriers were detected by these checks."
        )
    if guidance_lines:
        reasoning += (
            f" {guidance_lines} versioned Samanta guidance entries were retrieved to support the recommendations."
        )

    output = AIAnalysisOutput(
        document_summary=_build_summary(text, stats),
        barriers=barriers,
        missing_information=missing_information,
        simplification_suggestions=simplification_suggestions,
        overall_reasoning=reasoning,
        confidence=None,
    )
    return output, checks
