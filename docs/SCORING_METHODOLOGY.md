# Scoring Methodology

The accessibility score is deterministic, explainable, and computed only in plain Python
(`backend/app/services/scoring_service.py`). No model sets, adjusts, or overrides the
score, and model-reported confidence is never used.

## 1. Separating score and coverage

Coverage and score answer two different questions:

- **Coverage** asks: how many of the twelve registered checks could actually be applied
  and assessed for this document?
- **Score** asks: among observed/inferred barriers, how severe are the deductions?

Coverage is always reported separately, even when a numeric score exists.

| Coverage | `coverage_status` | `score` | `score_label` |
|---|---|---|---|
| < 70% | `limited` | `null` | `Limited assessment` |
| 70% to < 100% | `partial` | numeric, capped at 99 | label from numeric score |
| 100% | `complete` | numeric 0–100 | label from numeric score |

Rules:
- `score` is `null` below 70% coverage; no pass/fail conclusion is implied.
- A perfect 100 requires 100% coverage. With partial coverage a perfect deduction-free
  result is capped at 99.
- Coverage = `round(assessed / total * 100, 1)` where `total` is the number of registered
  checks (12), and a check counts as assessed when its `status` is not
  `not_assessed`/`unable_to_determine` and its `outcome` is not `unavailable`.
- With no checks, coverage is 0% and the result is `Limited assessment`.

## 2. Deductions

Starting score is 100. For each barrier category, **only the worst severity** among
assessed findings deducts points (multiple findings in the same category do not stack):

| Category | Low | Medium | High |
|---|---:|---:|---:|
| `language_accessibility` | 5 | 10 | 20 |
| `readability` | 5 | 10 | 20 |
| `instruction_clarity` | 5 | 10 | 20 |
| `visual_document_accessibility` | 5 | 10 | 15 |
| `digital_accessibility` | 5 | 10 | 15 |
| `information_completeness` | 5 | 10 | 15 |

- Findings with `assessment_status` of `not_assessed` or `unable_to_determine` do not
  deduct.
- Score is clamped to `[0, 100]`.
- Missing-information findings are expressed as assessed findings when the rule could
  determine the information is absent (e.g. no contact info in an action-oriented notice);
  checks that cannot be applied at all are marked unavailable and excluded from coverage.
  They do not create findings.

## 3. Score labels

| Score | Label |
|---|---|
| 85–100 | Good Accessibility |
| 65–84 | Fair - Some Improvements Needed |
| 40–64 | Needs Improvement |
| 0–39 | Significant Barriers Found |
| `null` (coverage < 70%) | Limited assessment |

## 4. The twelve checks

Coverage denominator is always 12:

| `check_id` | Category | Primary signals |
|---|---|---|
| `readability_complexity` | readability | Flesch Reading Ease and difficult-word ratio on sufficient text. |
| `language_clarity` | language_accessibility | Formal/legal marker density. |
| `heading_document_structure` | visual_document_accessibility | Heading cues and dense unbroken blocks. |
| `lists_and_instructions` | instruction_clarity | Numbered/bulleted lists in action-oriented documents. |
| `eligibility_requirements` | information_completeness | Eligibility / who-can-apply language. |
| `required_documents` | information_completeness | Named required document types or a "documents required:" list — not generic "submit the documents". |
| `deadlines` | information_completeness | Explicit calendar date alongside deadline wording. |
| `contact_information` | information_completeness | Phone/helpdesk/email/address contact details. |
| `application_steps` | instruction_clarity | Step-like action instructions. |
| `alternative_access_methods` | digital_accessibility | Offline/assisted/in-person/helpdesk alternatives. |
| `digital_accessibility_indicators` | digital_accessibility | Online portal/digital access requirements and quality signals. |
| `inclusion_related_barriers` | language_accessibility | Exclusionary wording (e.g. "able-bodied only", "only men"). |

Some checks return `unavailable` (`not_assessed` or `unable_to_determine`) when the
document lacks enough English text or the feature does not apply (for example a very
short informational notice has no eligibility/application-step content to assess). For
non-Latin/unsupported scripts, all twelve checks are marked unavailable and coverage is
0%, so no score is issued.

## 5. Unsupported scripts and language scope

The check engine is English-only. Documents whose alphabetic content is not
predominantly Latin script are detected and reported as unsupported:
- All twelve checks: `status="not_assessed"`, `outcome="unavailable"`.
- `score=null`, `score_label="Limited assessment"`, `coverage_percent=0`.
- Summary and reasoning explain that English-only checks were not applied and no score
  is issued.

## 6. Worked examples (measured by `evaluation/evaluate.py`)

| Case | Coverage | Score | Label |
|---|---:|---:|---|
| Demo 1 — complicated scholarship notice | 100% | 20 | Significant Barriers Found |
| Demo 2 — simple scholarship notice | 100% | 95 | Good Accessibility |
| Demo 3 — unclear public health advisory | 100% | 30 | Significant Barriers Found |
| Demo 4 — missing-information admission notice | 100% | 45 | Needs Improvement |
| Online-only scheme notice | 100% | 55 | Needs Improvement |
| Inclusive accessible notice fixture | 100% | 100 | Good Accessibility |
| Exclusionary wording fixture | 100% | 75 | Fair - Some Improvements Needed |
| Unsupported Hindi script fixture | 0% | none | Limited assessment |
| Short library closure notice (50% coverage) | 50% | none | Limited assessment |
| Vague housing notice | 100% | 40 | Needs Improvement |

## 7. What the score is not

- It is not a legal compliance rating or a WCAG conformance score.
- It is not a certified measurement of accessibility for all readers.
- It reflects only the twelve documented rule checks for English text; a document can pass
  these checks and still have real accessibility problems (e.g. inaccessible PDF tags,
  missing sign-language versions, or cognitive barriers not covered by the rules).
- Coverage below 70% intentionally yields no score to avoid overstating confidence.
