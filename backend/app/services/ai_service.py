"""
AI analysis service.

Provides a provider-neutral interface `analyze_document(text, db)` that
returns a validated `AIAnalysisOutput`. Two providers are supported:

  - "mock": A deterministic, offline analysis built from the rule-based NLP
            checks in nlp_service.py. This is Samanta AI's DEMO MODE -
            it requires no API key and costs nothing to run.
  - "llm":  Calls a real LLM using an OpenAI-compatible Chat Completions API.
            The response is parsed as JSON and strictly validated with
            Pydantic. If the LLM output is invalid or the call fails for any
            reason, we safely fall back to the mock analysis rather than
            crashing the application.

IMPORTANT (see docs/responsible_ai.md and scoring_service.py):
The AI/LLM layer only produces *findings* (barriers, suggestions). It never
calculates the final numerical accessibility score itself - that is always
done deterministically in Python (scoring_service.py) from the structured
barrier list, so the score stays explainable and reproducible.
"""
import json
import logging
from typing import List

import httpx

from app.config import get_settings
from app.schemas.analysis import AIAnalysisOutput, BarrierFinding, SimplificationSuggestion
from app.services import nlp_service, rag_service

logger = logging.getLogger("samanta.ai_service")


# ---------------------------------------------------------------------------
# Mock / demo provider (deterministic, offline, free)
# ---------------------------------------------------------------------------

def _mock_analyze(text: str, db) -> AIAnalysisOutput:
    stats = nlp_service.compute_text_statistics(text)
    structure = nlp_service.detect_structure_signals(text)

    barriers: List[BarrierFinding] = []
    missing_information: List[str] = []
    categories_found: List[str] = []

    # --- Readability ---
    if stats.flesch_reading_ease < 30 or stats.difficult_word_ratio > 0.22:
        severity = "high"
    elif stats.flesch_reading_ease < 50 or stats.difficult_word_ratio > 0.15:
        severity = "medium"
    elif stats.flesch_reading_ease < 65:
        severity = "low"
    else:
        severity = None
    if severity:
        categories_found.append("readability")
        barriers.append(BarrierFinding(
            category="readability",
            severity=severity,
            title="Complex vocabulary and sentence structure",
            description=(
                f"The document has a Flesch Reading Ease score of {stats.flesch_reading_ease} "
                f"({nlp_service.readability_label(stats.flesch_reading_ease)}) and roughly "
                f"{int(stats.difficult_word_ratio * 100)}% difficult words. This reading level "
                "may be hard for many readers, including students and non-native English speakers."
            ),
            evidence=f"Average sentence length: {stats.avg_sentence_length} words. "
                     f"{int(stats.long_sentence_ratio * 100)}% of sentences exceed 25 words.",
            recommendation="Rewrite long, complex sentences using shorter, everyday words.",
        ))

    # --- Language accessibility ---
    # Deterministic heuristic: we cannot know if a translation exists, but we can
    # flag official/legal register that historically maps to translation need.
    formal_markers = ["shall", "hereby", "aforementioned", "requisite", "furnish", "stipulated"]
    formal_hits = sum(text.lower().count(word) for word in formal_markers)
    if formal_hits >= 3:
        lang_severity = "high"
    elif formal_hits >= 1:
        lang_severity = "medium"
    else:
        lang_severity = None
    if lang_severity:
        categories_found.append("language_accessibility")
        barriers.append(BarrierFinding(
            category="language_accessibility",
            severity=lang_severity,
            title="Formal/legal language may need translation or simplification",
            description=(
                "The document relies on formal, legalistic English. There is no indication "
                "that a regional-language version or simplified summary is offered, which may "
                "exclude readers who are more comfortable in a regional language."
            ),
            evidence=f"Detected {formal_hits} instance(s) of formal/legal terms (e.g. 'shall', 'requisite', 'stipulated').",
            recommendation="Provide a plain-language summary and, where possible, a regional-language version.",
        ))

    # --- Instruction clarity ---
    clarity_issues = 0
    if not structure.has_deadline_mention:
        clarity_issues += 1
        missing_information.append("A clear deadline or last date was not found.")
    if not structure.has_bullet_or_numbered_list:
        clarity_issues += 1
    if clarity_issues >= 2:
        clarity_severity = "high"
    elif clarity_issues == 1:
        clarity_severity = "medium"
    else:
        clarity_severity = None
    if clarity_severity:
        categories_found.append("instruction_clarity")
        barriers.append(BarrierFinding(
            category="instruction_clarity",
            severity=clarity_severity,
            title="Application steps are not clearly listed",
            description=(
                "The document does not present the required steps as a clear, numbered "
                "sequence, and/or does not state an explicit deadline. This can make it hard "
                "for a reader to know exactly what to do and by when."
            ),
            evidence="No numbered/bulleted step list detected." if not structure.has_bullet_or_numbered_list else "No explicit deadline detected.",
            recommendation="Add a short numbered list of steps and state the exact deadline date.",
        ))

    # --- Visual / document accessibility ---
    visual_issues = 0
    if not structure.has_headings:
        visual_issues += 1
    if structure.long_document_dense_block:
        visual_issues += 1
    if visual_issues >= 2:
        visual_severity = "high"
    elif visual_issues == 1:
        visual_severity = "medium"
    else:
        visual_severity = None
    if visual_severity:
        categories_found.append("visual_document_accessibility")
        barriers.append(BarrierFinding(
            category="visual_document_accessibility",
            severity=visual_severity,
            title="Poor document structure",
            description=(
                "The document lacks clear section headings and/or contains very large blocks "
                "of unbroken text, which can be difficult to scan, including for people using "
                "screen readers or with cognitive or visual difficulties."
            ),
            evidence=f"Headings detected: {structure.has_headings}. Longest paragraph is dense: {structure.long_document_dense_block}.",
            recommendation="Break the document into short sections with clear headings and shorter paragraphs.",
        ))

    # --- Digital accessibility ---
    if structure.has_online_only_language:
        categories_found.append("digital_accessibility")
        barriers.append(BarrierFinding(
            category="digital_accessibility",
            severity="medium",
            title="Depends on an online portal with no alternative mentioned",
            description=(
                "The document requires applicants to use an online portal or website, but does "
                "not mention any offline or assisted alternative for people with limited digital "
                "access or skills."
            ),
            evidence="Online-only language detected (e.g. 'digital portal', 'apply online') without an offline alternative.",
            recommendation="Mention an alternative option such as a helpdesk, phone number, or in-person assistance.",
        ))

    # --- Information completeness ---
    if not structure.has_contact_info:
        missing_information.append("No contact information (phone/email) was found.")
        categories_found.append("information_completeness")
        barriers.append(BarrierFinding(
            category="information_completeness",
            severity="medium",
            title="Missing contact information",
            description="The document does not appear to include a phone number, email, or other way to ask questions.",
            evidence="No contact pattern detected in the text.",
            recommendation="Add a contact phone number or email for questions.",
        ))

    # --- Simplification suggestions (very simple rule-based demo rewriter) ---
    simplification_suggestions = _generate_simplification_suggestions(text)

    # --- Retrieve RAG guidance to enrich reasoning text ---
    guidance = rag_service.build_guidance_context(db, list(dict.fromkeys(categories_found))) if categories_found else ""

    if barriers:
        top = sorted(barriers, key=lambda b: {"high": 3, "medium": 2, "low": 1}[b.severity], reverse=True)[:2]
        reasoning = (
            "This assessment is based on deterministic readability statistics and document "
            "structure checks (DEMO MODE - no external AI model was called). "
            f"The most significant issues found were: {', '.join(b.title.lower() for b in top)}."
        )
    else:
        reasoning = (
            "This assessment is based on deterministic readability statistics and document "
            "structure checks (DEMO MODE - no external AI model was called). "
            "No major accessibility barriers were detected using these checks."
        )
    if guidance:
        reasoning += " Relevant accessibility guidance was retrieved to support the recommendations above."

    summary = _build_summary(text, stats)

    return AIAnalysisOutput(
        document_summary=summary,
        barriers=barriers,
        missing_information=missing_information,
        simplification_suggestions=simplification_suggestions,
        overall_reasoning=reasoning,
        confidence=0.7 if barriers else 0.6,
    )


def _build_summary(text: str, stats: nlp_service.TextStatistics) -> str:
    snippet = " ".join(text.split()[:25])
    return (
        f"This document contains about {stats.word_count} words. "
        f"It begins: \"{snippet}...\""
        if stats.word_count > 25 else f"This document contains about {stats.word_count} words."
    )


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


def _generate_simplification_suggestions(text: str, max_suggestions: int = 3) -> List[SimplificationSuggestion]:
    """
    Very simple, transparent rule-based simplifier used in DEMO MODE.
    Finds sentences containing known "hard" words/phrases and proposes a
    simplified version using a small replacement dictionary. This is NOT a
    full paraphraser - it's an explainable, deterministic demonstration.
    """
    import re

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
                suggestions.append(SimplificationSuggestion(original=sentence.strip(), simplified=simplified.strip()))
        if len(suggestions) >= max_suggestions:
            break

    return suggestions


# ---------------------------------------------------------------------------
# Real LLM provider (OpenAI-compatible Chat Completions API)
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are an accessibility and plain-language auditor for public service documents.

Your job is to identify BARRIERS IN THE DOCUMENT/SERVICE - never to judge or classify people.

Analyze the given document text and return ONLY a JSON object with this exact structure
(no markdown fences, no extra commentary):

{
  "document_summary": "one short paragraph summarizing what the document is about",
  "barriers": [
    {
      "category": "language_accessibility | readability | instruction_clarity | visual_document_accessibility | digital_accessibility | information_completeness",
      "severity": "low | medium | high",
      "title": "short title",
      "description": "clear explanation of the barrier",
      "evidence": "short quote or excerpt from the document",
      "recommendation": "concrete suggestion to fix it"
    }
  ],
  "missing_information": ["list of missing details, e.g. missing deadline"],
  "simplification_suggestions": [
    {"original": "complex sentence from the document", "simplified": "simpler rewrite"}
  ],
  "overall_reasoning": "a short paragraph explaining the overall assessment",
  "confidence": 0.0-1.0
}

Relevant accessibility guidance you may use to ground your recommendations:
{guidance}
"""


def _call_llm(text: str, guidance: str) -> dict:
    settings = get_settings()
    system_prompt = SYSTEM_PROMPT.replace("{guidance}", guidance or "(no specific guidance retrieved)")

    payload = {
        "model": settings.LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Document text to analyze:\n\n{text[:8000]}"},
        ],
        "temperature": 0.2,
    }
    headers = {
        "Authorization": f"Bearer {settings.LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    url = f"{settings.LLM_API_BASE_URL.rstrip('/')}/chat/completions"

    with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
        response = client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()

    content = data["choices"][0]["message"]["content"]
    # Some models wrap JSON in markdown code fences - strip those defensively.
    content = content.strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.lower().startswith("json"):
            content = content[4:]
    return json.loads(content)


def _llm_analyze(text: str, db) -> AIAnalysisOutput:
    """
    Calls the real LLM and validates its response. Falls back to the mock
    analysis if the call fails or the response is invalid, so the
    application never crashes because of a bad AI response.
    """
    # Use a broad guidance context up front (category-specific retrieval
    # happens more precisely once barriers are known, but for a single LLM
    # call we provide the full local guideline set as grounding context).
    all_categories = [
        "language_accessibility", "readability", "instruction_clarity",
        "visual_document_accessibility", "digital_accessibility", "information_completeness",
    ]
    guidance = rag_service.build_guidance_context(db, all_categories)

    try:
        raw = _call_llm(text, guidance)
        return AIAnalysisOutput.model_validate(raw)
    except Exception as exc:  # noqa: BLE001 - intentionally broad: never crash on AI failure
        logger.warning("LLM analysis failed or returned invalid data (%s). Falling back to demo mode.", exc)
        fallback = _mock_analyze(text, db)
        fallback.overall_reasoning = (
            "Note: the real AI provider was unavailable or returned an invalid response, "
            "so this result was generated using Samanta AI's offline demo analysis instead. "
        ) + fallback.overall_reasoning
        return fallback


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def analyze_document(text: str, db) -> tuple[AIAnalysisOutput, str]:
    """
    Analyze document text and return (result, ai_mode_used).
    ai_mode_used is "mock" or "llm" so the API/UI can clearly label results.
    """
    settings = get_settings()
    if settings.is_demo_mode:
        return _mock_analyze(text, db), "mock"
    return _llm_analyze(text, db), "llm"
