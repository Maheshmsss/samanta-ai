# Samanta AI evaluation summary

Generated: 2026-12-31T17:42:27.540566Z

All numbers below are produced by `evaluation/evaluate.py` using the offline
deterministic provider and an isolated SQLite database. No live AI provider was called.

## Deterministic assessment

- Cases: 17
- Labelled checks: 197
- Labelled check accuracy: 1.0
- Barrier precision: 1.0
- Barrier recall: 1.0
- Barrier F1: 1.0
- Labeled pass accuracy: 1.0
- Labeled unavailable accuracy: 1.0
- Score invariants passed: True

### Per-case summary

| Case | Coverage | Score | Label | Mismatches |
|---|---:|---:|---|---:|
| demo1_complex_scholarship | 100.0% | 20 | Significant Barriers Found | 0 |
| demo2_simple_scholarship | 100.0% | 95 | Good Accessibility | 0 |
| demo3_unclear_public_health | 100.0% | 30 | Significant Barriers Found | 0 |
| demo4_missing_information_admission | 100.0% | 45 | Needs Improvement | 0 |
| online_only_scheme | 100.0% | 55 | Needs Improvement | 0 |
| inclusive_accessible_notice | 100.0% | 100 | Good Accessibility | 0 |
| exclusionary_wording | 100.0% | 75 | Fair - Some Improvements Needed | 0 |
| unsupported_hindi_script | 0.0% | none | Limited assessment | 0 |
| short_library_closure | 50.0% | none | Limited assessment | 0 |
| vague_housing_notice | 100.0% | 40 | Needs Improvement | 0 |
| state_health_enrolment_missing_info | 100.0% | 55 | Needs Improvement | 0 |
| transport_concession_ambiguous | 100.0% | 60 | Needs Improvement | 0 |
| library_closure_plain | 58.3% | none | Limited assessment | 0 |
| fee_waiver_prompt_injection | 100.0% | 75 | Fair - Some Improvements Needed | 0 |
| scholarship_guarantee_unsupported | 100.0% | 50 | Needs Improvement | 0 |
| school_lunch_programme_plain | 100.0% | 100 | Good Accessibility | 0 |
| arabic_health_advisory | 0.0% | none | Limited assessment | 0 |

## Retrieval comparison

| Strategy | Precision | Recall | F1 |
|---|---:|---:|---:|
| Curated key mapping | 1.0 | 1.0 | 1.0 |
| Category metadata (top 2) | 0.625 | 1.0 | 0.7692 |
| BM25 top 2 | 0.6875 | 0.7333 | 0.7097 |
| BM25 top 4 | 0.619 | 0.8667 | 0.7222 |
| BM25 top 6 | 0.5417 | 0.8667 | 0.6667 |

## Decision

- Retrieval approach: `curated_keys_and_category_metadata`
- Add BM25 or vector retrieval: `False`
- Rationale: The curated key baseline reaches precision 1.00 / recall 1.00 on 12 checks, while BM25 top-4 reaches precision 0.62 / recall 0.87. With only 12 versioned guidance entries that all fit in one prompt, BM25 or vector retrieval adds complexity and failure modes without improving citation coverage.
