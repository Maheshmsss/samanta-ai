# Architecture

## Pipeline Overview

```
INPUT (PDF or pasted text)
  │
  ▼
PDF/Text Extraction        (backend/app/services/pdf_service.py — PyMuPDF)
  │
  ▼
Text Cleaning               (whitespace normalization, structure preserved)
  │
  ▼
Deterministic NLP Analysis  (backend/app/services/nlp_service.py)
  │   - Flesch Reading Ease / Flesch-Kincaid Grade (custom, dependency-light implementation)
  │   - Sentence length, difficult-word ratio
  │   - Structure signals: headings, lists, contact info, deadlines, online-only language
  ▼
AI / LLM Analysis           (backend/app/services/ai_service.py)
  │   - "mock" provider: deterministic, built from the NLP + structure signals above
  │   - "llm" provider: OpenAI-compatible Chat Completions API, strict JSON schema
  ▼
Barrier Classification      (AIAnalysisOutput.barriers — Pydantic-validated)
  │
  ▼
RAG / Guideline Retrieval   (backend/app/services/rag_service.py)
  │   - Local JSON knowledge base of short, original accessibility guidance
  │   - Keyword/category-based retrieval (see "RAG Design" below)
  ▼
Explainable Scoring         (backend/app/services/scoring_service.py — pure Python)
  │
  ▼
Recommendations + Simplified Language Suggestions
  │
  ▼
Explainable Report (API response + frontend Results/Report pages)
```

## Separation of Concerns

The project deliberately separates:

- **A. Deterministic checks** — `nlp_service.py`. Pure statistics and regex-based structure
  heuristics. No AI involved. Always available, fast, free, reproducible.
- **B. AI/LLM analysis** — `ai_service.py`. Produces *findings* (barriers, missing info,
  simplification suggestions) as structured JSON, validated with Pydantic
  (`AIAnalysisOutput`). Never trusted blindly — malformed responses trigger a safe fallback.
- **C. Scoring** — `scoring_service.py`. A pure, deterministic Python function that turns a
  list of structured barrier findings into a 0–100 score. The AI never calculates the score
  itself.
- **D. Recommendations** — produced by the AI service, but grounded by retrieved guidance
  from the RAG service where possible.

This separation means: even if an LLM is unavailable or hallucinates, deterministic checks
and score calculation continue to work, and the system degrades gracefully.

## RAG Design

Samanta AI implements a lightweight, explainable RAG pipeline:

```
user document
    │
    ▼
barrier category identified (deterministic checks + AI)
    │
    ▼
retrieve_guidelines_for_category(category)   — backend/app/services/rag_service.py
    │
    ▼
guideline text included in LLM prompt / used to enrich reasoning text
    │
    ▼
recommendation generated (grounded in guidance, not just model memory)
```

For this prototype, retrieval is a simple **category-match lookup** against a small local
JSON knowledge base (`data/guidelines/guidelines.json`, ~12 short entries covering all six
barrier categories) rather than a full vector database. This is a deliberate simplification
appropriate for a prototype's knowledge base size. The retrieval function
(`retrieve_guidelines_for_category`) is written as a clean, swappable interface — it can be
upgraded to embeddings/vector search (e.g. FAISS, pgvector) later without changing any
calling code.

## Structured AI Output Contract

All AI providers (mock or real LLM) must return an object matching this schema
(`backend/app/schemas/analysis.py::AIAnalysisOutput`):

```json
{
  "document_summary": "...",
  "barriers": [
    {
      "category": "readability",
      "severity": "high",
      "title": "...",
      "description": "...",
      "evidence": "...",
      "recommendation": "..."
    }
  ],
  "missing_information": ["..."],
  "simplification_suggestions": [{"original": "...", "simplified": "..."}],
  "overall_reasoning": "...",
  "confidence": 0.82
}
```

If the real LLM returns invalid JSON or a response that fails Pydantic validation, the
backend logs a warning and transparently falls back to the deterministic mock analysis
instead of crashing (`ai_service.py::_llm_analyze`).

## Scoring Formula

```
score = 100
for each barrier category (only the WORST severity per category counts):
    score -= deduction[category][severity]
score = clamp(score, 0, 100)
```

| Category | Low | Medium | High |
|---|---|---|---|
| Language accessibility | -5 | -10 | -20 |
| Readability | -5 | -10 | -20 |
| Instruction clarity | -5 | -10 | -20 |
| Visual/document accessibility | -5 | -10 | -15 |
| Digital accessibility | -5 | -10 | -15 |
| Information completeness | -5 | -10 | -15 |

## Database Schema

- **Analysis** — id, filename, input_type, extracted_text, score, summary,
  overall_reasoning, confidence, ai_mode, missing_information_json,
  simplification_suggestions_json, created_at
- **Barrier** — id, analysis_id (FK), category, severity, title, description, evidence,
  recommendation
- **Guideline** — id, category, title, content, source

## Data Flow (request lifecycle)

1. Frontend sends `multipart/form-data` with either a `file` or `text` field to
   `POST /api/analyze`.
2. Backend validates input (file type, size, non-empty text).
3. PDF text is extracted (if applicable) and cleaned.
4. `ai_service.analyze_document()` runs the mock or LLM pipeline, informed by RAG guidance.
5. `scoring_service.calculate_score()` computes the final score from structured barriers.
6. Results are persisted to SQLite and returned as JSON.
7. Frontend stores the result in React context and renders Results/Report pages.
