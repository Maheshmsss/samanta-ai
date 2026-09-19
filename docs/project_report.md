# Project Report: Samanta AI

## Executive Summary

Samanta AI is an AI-powered accessibility gap auditor for public and community service
documents. It analyzes notices, forms, and instructions to identify barriers across
language, readability, instruction clarity, visual/document design, digital access, and
information completeness — producing an explainable accessibility score and actionable
recommendations. The project is a prototype built for the 1M1B AI for Sustainability Virtual
Internship, aligned primarily with SDG 10 (Reduced Inequalities).

## Problem Statement

How might we use AI to identify accessibility barriers in public and community services so
that people with different abilities, languages, literacy levels, and digital access can use
those services more equally?

Public notices are frequently written in dense, formal language with unclear instructions
and poor visual structure. A person may be fully eligible for a benefit or service and still
fail to access it because the document describing it is hard to understand or navigate.

## Target Users

**Primary users** (organizations that would use Samanta AI to audit their own materials):
government/public-service organizations, colleges and universities, hospitals, banks and
public-facing institutions, NGOs, and community organizations.

**Indirect beneficiaries** (people who benefit when organizations act on the findings):
students, elderly users, people with disabilities, people with limited digital skills,
people who prefer regional languages, and people with lower literacy levels.

## Existing Problem / Context

This is not a claim of a novel, unsolved problem — plain-language guidelines, readability
tools, and accessibility checklists already exist individually. Samanta AI's contribution is
combining several of these ideas — document analysis, readability scoring, instruction
clarity checks, digital accessibility signals, explainable AI scoring, and RAG-grounded
recommendations — into a single, India-context-aware, explainable audit workflow aimed
specifically at public-service documents.

## Proposed Solution

A web application where an organization uploads a document (PDF or pasted text) and receives:
1. A 0–100 accessibility score with a plain-language interpretation.
2. A categorized list of barriers with severity, evidence, and recommendations.
3. A list of missing information (e.g. no deadline, no contact info).
4. Plain-language rewrite suggestions for complex sentences.
5. A downloadable/printable full report.

## AI Components

- **Deterministic NLP**: readability formulas (Flesch Reading Ease, Flesch-Kincaid Grade)
  and rule-based structure/instruction-clarity/digital-access heuristics.
- **LLM analysis** (optional, provider-neutral): an OpenAI-compatible Chat Completions API
  call that returns structured JSON findings, validated with Pydantic.
- **RAG (Retrieval-Augmented Generation)**: a small local knowledge base of original,
  short accessibility/plain-language guidance, retrieved by barrier category to ground
  recommendations.
- **Explainable scoring**: a deterministic Python formula converts structured findings into
  a reproducible numeric score — the AI never invents the score itself.
- **Prompt engineering**: the LLM system prompt enforces the "identify barriers in the
  system, not the person" framing and a strict JSON output contract.

## System Architecture

See [architecture.md](architecture.md) for the full pipeline diagram. In summary:

```
PDF/Text → Cleaning → Deterministic NLP checks → AI analysis (mock or LLM)
  → Structured barrier list → RAG-grounded recommendations → Deterministic scoring
  → Explainable report (API + frontend)
```

## Workflow / Data Flow

1. User uploads a PDF or pastes text on the Analyze page.
2. Backend extracts and cleans the text.
3. Deterministic checks compute readability and structure statistics.
4. The AI service (mock or real LLM) produces structured barrier findings, informed by
   retrieved accessibility guidance (RAG).
5. The scoring engine calculates a final 0–100 score from the structured findings.
6. Results are saved to SQLite and returned to the frontend.
7. The user views the Results page (score, barriers, recommendations, simplified text) and
   can open the full printable Report.

## RAG Approach

A lightweight, explainable RAG pipeline retrieves short, original accessibility guidance
from a local JSON knowledge base by barrier category, and includes it in the LLM prompt (or
uses it to enrich the demo-mode reasoning text). This grounds recommendations in stated
guidance rather than purely model memory, and is intentionally simple (keyword/category
match) so it is easy to understand, audit, and later upgrade to embeddings/vector search.

## Responsible AI

See [responsible_ai.md](responsible_ai.md) for full detail. Key points: the system evaluates
documents/services, not people; every finding has evidence; the score is deterministic and
reproducible; AI recommendations require human review before any real service is changed;
and limitations (readability-formula bias, LLM variability, no translation) are disclosed.

## Privacy

Only what is needed to generate a report is stored (extracted text, score, findings). No
personal data about individual end users of the audited service is collected. Uploaded file
type and size are validated, filenames are sanitized, and files are never executed.

## Testing

33 automated backend tests (pytest) cover: PDF text extraction (valid, empty, invalid,
scanned/blank), readability calculations, deterministic structure detection, scoring logic
(including score clamping and per-category worst-severity handling), AI output schema
validation (including rejection of invalid severities), safe fallback behavior when the LLM
returns malformed JSON or the network call fails, and the full analyze/health/guidelines API
surface including error handling for missing input, invalid file types, and oversized files.

## Expected Impact

If adopted by organizations that publish public-facing notices, Samanta AI could help them
identify and fix common accessibility barriers before publishing — potentially making
scholarships, health guidance, and admissions information easier to understand for a wider
range of readers. This is a qualitative, expected benefit; no measured impact data exists yet
for this prototype.

## Limitations

- Automated checks are heuristics, not a guarantee of real-world accessibility.
- No real translation capability.
- Readability formulas may be less accurate for Indian English / regional-language text.
- LLM mode requires an API key and network access; can be less reliable than deterministic
  checks in edge cases (mitigated by automatic fallback to demo mode).
- Prototype-scale RAG knowledge base (~12 entries); would need expansion for production use.

## Future Scope

- Real multilingual/regional-language analysis and translation
- Vector-search-based RAG over a larger guideline corpus
- Organization dashboards to track accessibility improvements over time
- Integration with real accessibility testing tools (e.g., screen reader simulation)
- Batch processing for multiple documents at once

## SDG Alignment

- **SDG 10 — Reduced Inequalities** (primary): directly targets unequal access to
  information and public services caused by document design.
- **SDG 4 — Quality Education**: makes scholarship and admission notices easier to
  understand.
- **SDG 16 — Peace, Justice and Strong Institutions**: supports more transparent, accessible
  public institutions.
