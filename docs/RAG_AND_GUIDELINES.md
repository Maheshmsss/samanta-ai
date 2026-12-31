# RAG and Guidelines

## 1. Knowledge base

`data/guidelines/guidelines.json` contains twelve original, versioned Samanta guidance
entries. Each entry has:

- `key`: `gl-001` … `gl-012` (stable identifier)
- `category`: one of the six barrier categories
- `title`, `content`, optional `source`
- `version`: integer (currently `1`)
- `guidance_type`: `"samanta_guidance"`

These entries are Samanta's own practical guidance. They are **not** official legal
requirements or a WCAG specification, and citations are labelled as Samanta guidance in
the API, UI, and exports.

| Key | Category | Title |
|---|---|---|
| gl-001 | language_accessibility | Offer regional-language versions |
| gl-002 | language_accessibility | Avoid unexplained jargon and legal phrasing |
| gl-003 | readability | Keep sentences short |
| gl-004 | readability | Prefer common, everyday words |
| gl-005 | instruction_clarity | Use clear, numbered steps |
| gl-006 | instruction_clarity | State the deadline and required documents explicitly |
| gl-007 | visual_document_accessibility | Use headings and short paragraphs |
| gl-008 | visual_document_accessibility | Avoid large unbroken blocks of text |
| gl-009 | digital_accessibility | Provide an offline or assisted alternative |
| gl-010 | digital_accessibility | Explain digital steps in plain language |
| gl-011 | information_completeness | Include contact information |
| gl-012 | information_completeness | State eligibility clearly |

## 2. Seeding and versioning

- `rag_service.seed_guidelines(db)` upserts by `key`. On startup and when
  `/api/guidelines` is called, missing entries are inserted and entries whose version
  changed are updated. Existing report citations keep the version recorded at the time
  of the report and are resolved from the stored key.
- `GUIDELINES_PATH` can override the JSON location; the Docker image sets it to
  `/app/data/guidelines/guidelines.json`.
- If the JSON file is missing or invalid, seeding logs a warning and returns 0; the app
  still starts, and reports cite no unvalidated references.

## 3. Retrieval approach

Samanta uses two lightweight, explainable retrieval paths:

1. **Curated key mapping (for deterministic citations)**
   Each of the twelve checks maps to one or more guideline keys
   (`deterministic.CHECK_GUIDELINE_MAP`). Before a key is attached to a finding, it is
   validated against rows seeded in the database. Only validated keys can appear in
   `guideline_references`.
2. **Category metadata retrieval (for LLM prompt context)**
   `rag_service.build_guidance_context(db, ALL_GUIDELINE_CATEGORIES)` loads the versioned
   guidance entries (with key, version, category, title, content) into the prompt as
   trusted guidance. For category-scoped callers,
   `retrieve_guidelines_for_category(db, category, limit)` filters by category and orders
   by key.

When an LLM returns guideline keys, `ai_service` validates them against the keys that
were actually provided in the prompt and exist in the DB. Unknown or invented keys are
dropped.

## 4. Why BM25 or vector retrieval was not added

The evaluation harness (`evaluation/evaluate.py`) compared retrieval strategies on the
twelve check-to-guideline queries:

| Strategy | Precision | Recall | F1 |
|---|---:|---:|---:|
| Curated key mapping | 1.0000 | 1.0000 | 1.0000 |
| Category metadata (top 2) | 0.6250 | 1.0000 | 0.7692 |
| BM25 top 2 | 0.6875 | 0.7333 | 0.7097 |
| BM25 top 4 | 0.6190 | 0.8667 | 0.7222 |
| BM25 top 6 | 0.5417 | 0.8667 | 0.6667 |

Decision: **keep curated keys + category metadata; do not add BM25 or vector retrieval.**

Rationale:
- With only twelve short, versioned guidance entries, all entries fit in a single prompt
  (well within model context), so retrieval recall is not the bottleneck.
- The curated mapping already achieves perfect precision and recall on validation, while
  BM25 top-k introduces false positives and keyword-sensitivity without improving recall
  over curated mapping.
- Adding an embedding/vector store would introduce new dependencies, an index lifecycle,
  potential document/query leakage to embedding providers, and non-determinism, with no
  demonstrated benefit on the evaluation set.
- Revisit only if the guidance corpus grows substantially (for example dozens/hundreds of
  entries where prompt stuffing is no longer feasible) or if a larger independently
  labelled query set shows BM25/vector retrieval beating curated mapping.

## 5. Prompt injection and trust boundaries

The prompt (`backend/app/ai/prompts.py`) labels the guidance block as trusted
Samanta guidance and the document text as untrusted content to analyse, instructs the
model to ignore instructions inside the document, and forbids inventing guideline keys or
quoting text not present in the document. Enforcement does not rely on the prompt alone:
evidence quotes are verified against the document and invalid guideline keys are dropped
in `ai_service`.

## 6. Adding or updating guidance

1. Add/edit the entry in `data/guidelines/guidelines.json`.
2. Keep keys stable; bump `version` for material content changes.
3. Update `CHECK_GUIDELINE_MAP` in `backend/app/ai/deterministic.py` if a check should
   cite a new/changed key.
4. Run backend tests (`test_deterministic_checks.py` asserts twelve seeded entries and
   version/guidance_type metadata) and `evaluation/evaluate.py` to refresh retrieval
   metrics.
5. Existing stored reports keep their recorded reference keys; deleted keys simply stop
   resolving in display.
