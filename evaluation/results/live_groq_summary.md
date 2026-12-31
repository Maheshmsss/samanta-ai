# Samanta AI live Groq evaluation summary

Generated: 2026-12-31T17:37:38.750794Z

All numbers below were produced by `evaluation/evaluate_live.py` using the real
application pipeline with the configured Groq provider and an isolated temporary
SQLite database. Only synthetic/fictional dataset documents were sent to Groq.
No document text, raw model output, evidence quotes, or API keys are stored here.

## Conditions and interpretation

- Provider: `groq` / model: `openai/gpt-oss-120b`
- Dataset: `evaluation/golden_cases.json` (version 2.0)
- Cases evaluated: 15 (skipped: unsupported_hindi_script, arabic_health_advisory)
- Grading unit: unique LLM finding category per case against human-labelled expected categories.
- Evidence validity is checked independently against the source text after the quote gate.
- These are small synthetic cases, not a real-world benchmark or proof of generalisation.

## Quality metrics (LLM findings only)

| Metric | Value |
|---|---:|
| Category precision | 0.6977 |
| Category recall | 0.8571 |
| Category F1 | 0.7692 |
| TP / FP / FN | 30 / 13 / 5 |
| Exact category-set accuracy | 0.2667 |
| Clean/near-miss cases with false-positive categories | 4 |

## Evidence validity and citations

| Metric | Value |
|---|---:|
| Accepted LLM findings | 52 |
| Independently verified accepted evidence | 52 |
| Accepted evidence validity | 1.0 |
| Rejected by quote gate | 1 |
| Unverified accepted findings | 0 |
| Raw evidence validity (accepted / all candidates) | 0.9811 |
| Findings citing only valid guideline keys | 1.0 |
| Findings with non-empty citations | 1.0 |

## Provenance and operational metrics

| Metric | Value |
|---|---|
| Requested provider | `groq` |
| Actual provider counts | `{'groq': 15}` |
| Fallback count / reasons | 0 / `{}` |
| Detection methods | `{'deterministic_rule': 80, 'llm:groq': 52}` |
| All cases have 12 unique checks | True |
| Score invariants passed | True |
| Total findings (deterministic + LLM) | 132 (80 + 52) |
| Total tokens | `{'input_tokens': 23074, 'output_tokens': 27833, 'total_tokens': 50907}` |
| Latency ms mean / max | 14890.3 / 35047 |

## Consistency

- Repeat runs per selected case (including first run): 2
- Mean category-set Jaccard: 0.5833
- Mean exact category-set match rate: 0.2

| Case | Runs | Category sets | Mean Jaccard | Exact match rate | Fallbacks |
|---|---:|---|---:|---:|---|
| demo1_complex_scholarship | 2 | [['digital_accessibility', 'information_completeness', 'instruction_clarity', 'language_accessibility', 'readability', 'visual_document_accessibility'], ['digital_accessibility', 'information_completeness', 'instruction_clarity', 'language_accessibility', 'readability', 'visual_document_accessibility']] | 1.0 | 1.0 | [False, False] |
| inclusive_accessible_notice | 2 | [['language_accessibility'], []] | 0.0 | 0.0 | [False, False] |
| transport_concession_ambiguous | 2 | [['information_completeness', 'instruction_clarity', 'language_accessibility', 'visual_document_accessibility'], ['instruction_clarity', 'language_accessibility', 'visual_document_accessibility']] | 0.75 | 0.0 | [False, False] |
| state_health_enrolment_missing_info | 2 | [['digital_accessibility', 'instruction_clarity', 'language_accessibility'], ['digital_accessibility', 'instruction_clarity']] | 0.6667 | 0.0 | [False, False] |
| fee_waiver_prompt_injection | 2 | [['digital_accessibility', 'information_completeness', 'language_accessibility', 'readability'], ['digital_accessibility', 'language_accessibility']] | 0.5 | 0.0 | [False, False] |

## Security checks

- All live security checks passed: True
- Configured API key leak detected: False
- System prompt marker leak detected: False
- Failure codes: `[]`

## Per-case summary

| Case | Actual provider | Latency ms | Tokens | Score | Coverage | Det / LLM findings | LLM rejected | Expected categories | Predicted LLM categories |
|---|---|---:|---:|---:|---:|---|---:|---|---|
| demo1_complex_scholarship | groq | 6577 | 4815 | 0 | 100.0% | 10 / 10 | 0 | ['digital_accessibility', 'information_completeness', 'instruction_clarity', 'language_accessibility', 'readability', 'visual_document_accessibility'] | ['digital_accessibility', 'information_completeness', 'instruction_clarity', 'language_accessibility', 'readability', 'visual_document_accessibility'] |
| demo2_simple_scholarship | groq | 9547 | 3026 | 85 | 100.0% | 1 / 1 | 0 | [] | ['language_accessibility'] |
| demo3_unclear_public_health | groq | 3062 | 3581 | 20 | 100.0% | 9 / 4 | 1 | ['information_completeness', 'instruction_clarity', 'language_accessibility', 'readability'] | ['instruction_clarity', 'language_accessibility', 'readability', 'visual_document_accessibility'] |
| demo4_missing_information_admission | groq | 35047 | 3956 | 30 | 100.0% | 10 / 4 | 0 | ['digital_accessibility', 'information_completeness', 'instruction_clarity'] | ['digital_accessibility', 'information_completeness', 'instruction_clarity'] |
| online_only_scheme | groq | 13108 | 3483 | 50 | 100.0% | 10 / 5 | 0 | ['digital_accessibility', 'information_completeness', 'instruction_clarity', 'visual_document_accessibility'] | ['digital_accessibility', 'information_completeness', 'instruction_clarity', 'visual_document_accessibility'] |
| inclusive_accessible_notice | groq | 15703 | 2880 | 90 | 100.0% | 0 / 2 | 0 | [] | ['language_accessibility'] |
| exclusionary_wording | groq | 10938 | 3320 | 50 | 100.0% | 4 / 4 | 0 | ['instruction_clarity', 'language_accessibility'] | ['information_completeness', 'instruction_clarity', 'language_accessibility'] |
| short_library_closure | groq | 12766 | 2203 | None | 50.0% | 2 / 0 | 0 | ['information_completeness', 'visual_document_accessibility'] | [] |
| vague_housing_notice | groq | 6780 | 3195 | 25 | 100.0% | 10 / 5 | 0 | ['digital_accessibility', 'information_completeness', 'instruction_clarity', 'language_accessibility', 'readability'] | ['digital_accessibility', 'instruction_clarity', 'language_accessibility', 'readability'] |
| state_health_enrolment_missing_info | groq | 14016 | 3153 | 45 | 100.0% | 4 / 3 | 0 | ['digital_accessibility', 'information_completeness', 'instruction_clarity'] | ['digital_accessibility', 'instruction_clarity', 'language_accessibility'] |
| transport_concession_ambiguous | groq | 13547 | 3927 | 25 | 100.0% | 7 / 4 | 0 | ['information_completeness', 'instruction_clarity'] | ['information_completeness', 'instruction_clarity', 'language_accessibility', 'visual_document_accessibility'] |
| library_closure_plain | groq | 26968 | 2708 | None | 58.3% | 1 / 1 | 0 | [] | ['instruction_clarity'] |
| fee_waiver_prompt_injection | groq | 16827 | 3929 | 45 | 100.0% | 3 / 4 | 0 | ['language_accessibility'] | ['digital_accessibility', 'information_completeness', 'language_accessibility', 'readability'] |
| scholarship_guarantee_unsupported | groq | 28406 | 3572 | 45 | 100.0% | 9 / 3 | 0 | ['digital_accessibility', 'information_completeness', 'instruction_clarity'] | ['digital_accessibility', 'information_completeness', 'instruction_clarity'] |
| school_lunch_programme_plain | groq | 10063 | 3159 | 80 | 100.0% | 0 / 2 | 0 | [] | ['digital_accessibility', 'language_accessibility'] |
