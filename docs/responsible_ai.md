# Responsible AI

Samanta AI is built around one core principle:

> **Do not judge people. Identify barriers in the system.**

The system never classifies, scores, or profiles individual people. Its entire scope is
evaluating documents, instructions, and service design for accessibility barriers.

## Fairness

- All analysis targets the **document/service**, not any individual or group.
- The six barrier categories (language accessibility, readability, instruction clarity,
  visual/document accessibility, digital accessibility, information completeness) are
  properties of the *content*.
- The system does not collect demographics or personal data about readers of the audited
  service.
- The deterministic engine only covers English text; documents in unsupported scripts
  are reported as **not assessed** rather than guessed at.

## Transparency and provenance

- Every finding records how it was produced: `detection_method` (`deterministic_rule` or
  `llm:<provider>`), `assessment_status` (`observed`/`inferred`), `evidence_strength`,
  optional locatable `evidence`, `location`, and validated guidance citations.
- Every report records `requested_provider`, `actual_provider`, `model_name`,
  `fallback_flag`, `fallback_reason`, `analysis_status`, latency, and token usage.
  Deterministic fallback is never presented as a live model result.
- The score is **always** computed by deterministic Python code in
  `scoring_service.py` from validated findings and check coverage — never by an LLM.
- **Coverage is separate from score.** Below 70% check coverage, no numeric score is
  shown: the label is **"Limited assessment"**. A score of 100 requires 100% coverage.
- Model-reported confidence is not requested, ignored if returned, and returned as
  `null`. It never affects scoring.
- Retrieved guidance entries are labelled `guidance_type: "samanta_guidance"`. They are
  versioned Samanta guidance, **not** legal or WCAG standards or certification.

## Privacy and retention

- Reports are anonymous and protected by a high-entropy capability token. Only the
  token's SHA-256 hash is stored; the plaintext token is returned once and kept in the
  browser's localStorage, never in URLs. Tokens are sent only in the `X-Report-Token`
  header. There is no public report listing.
- Reports expire after **24 hours by default** (`REPORT_TTL_HOURS`) via a background
  purge loop, startup purge, and opportunistic deletion on access. Users can delete a
  report explicitly at any time.
- Uploads are validated (PDF signature, encryption check, page and size limits) and
  filenames sanitised. Files are never executed or stored on disk — only cleaned text is
  stored in the database with the report.
- Logs are structured JSON containing operational metadata only; document text, prompts,
  evidence, capability tokens, and API keys are never logged.
- When LangSmith tracing is enabled, inputs and outputs are hidden and only whitelisted
  metadata is sent. Tracing is off by default.
- In Groq/legacy modes, document text is sent to that external provider to generate
  findings; disclose this to users. Deterministic mode makes no external calls.
- Do not paste documents containing other people's personal data without a lawful basis.

## Human oversight

- Findings and recommendations are decision support, not instructions to change an
  official service automatically.
- The improvement assistant rewrites only a selected excerpt, never modifies the stored
  report or original document, verifies that dates, numbers, amounts, contacts, and URLs
  survive the rewrite, and flags human review when verification fails, when a placeholder
  for missing information was added, or when no safe rewrite exists.
- The UI, API, and exported reports show provenance, coverage, and check status so a
  reviewer can verify or dismiss findings.
- Samanta AI does not auto-publish, auto-translate, or replace real documents.

## Limitations

- Automated readability/structure heuristics simplify what makes a document accessible;
  they cannot capture real reader experience.
- The deterministic engine uses twelve rule checks over English text and can miss subtle
  semantic barriers; an LLM adds nuance but is still a statistical model and its
  findings require human validation.
- LLM findings are accepted only when their quoted evidence is found in the document;
  otherwise they are discarded. Guideline keys are validated against the knowledge base.
- Flesch readability formulas were developed for general English and may be less
  accurate for Indian English, code-mixed, or regional-language text.
- The tool does not perform translation into regional languages; it flags where a
  regional-language version may be needed (and notes unsupported scripts as not
  assessed).
- The tool does not verify legal/regulatory accessibility compliance (e.g. WCAG
  conformance, government mandates), does not inspect PDF tagging or screen-reader
  operability, and is not a certification. It is a helpful first-pass signal.

## Bias

- Readability formulas and English-only rules can disadvantage or under-serve documents
  written in other languages or dialects; disclosing this is why unsupported scripts get
  no score and coverage is shown explicitly.
- LLMs may perform unevenly across languages, dialects, and writing styles and may carry
  training-data biases. Prompt guidance and evidence verification reduce unsupported
  claims but do not eliminate bias.
- Guidance entries are authored practical recommendations, not an authoritative legal
  standard.

## Evaluation honesty

- Deterministic evaluation results (`docs/TESTING_AND_EVALUATION.md`) come from 17
  synthetic/hand-labelled cases authored alongside the rules; they validate intended rule
  behaviour and scoring invariants on that set, not universal accuracy.
- A live Groq evaluation ran on 15 synthetic cases (two unsupported-script cases
  excluded): LLM category precision 0.6977, recall 0.8571, F1 0.7692, exact category-set
  accuracy 0.2667, and repeat-run consistency mean Jaccard 0.5833. Accepted evidence
  quotes were independently verified (52/52), and prompt-injection/leak checks passed,
  but false positives and run-to-run variation are material limitations. LLM findings
  are treated as advisory leads, while deterministic checks and scoring remain the
  stable core.
- Automated accessibility checks and unit/E2E tests passed locally, but manual
  screen-reader, human keyboard, cross-browser, and zoom/reflow checks have not been
  performed and are needed before making accessibility conformance claims.
- Metrics reported in documentation are measured outputs from the harness and test
  suites; no unsupported accuracy claims are made.

## What this system does not do

- It does not diagnose, classify, or label any person.
- It does not claim to guarantee full accessibility.
- It does not replace accessibility experts, legal review, or usability testing with
  diverse real users.
