# Responsible AI

Samanta AI is built around one core principle:

> **Do not judge people. Identify barriers in the system.**

The system never classifies, scores, or profiles individual people. Its entire scope is
evaluating documents, instructions, and service design for accessibility barriers.

## Fairness

- All analysis targets the **document/service**, not any individual or group of people.
- The barrier categories (language, readability, instructions, structure, digital access,
  completeness) are properties of the *content*, defined independently of who reads it.
- The system does not collect or use any demographic or personal information about end
  users of the audited service.

## Transparency

- Every barrier finding includes **evidence** (a statistic or excerpt from the document) and
  a plain-language **description** of why it was flagged.
- The **accessibility score is always calculated by deterministic Python code**
  (`scoring_service.py`) from structured findings — never invented or estimated by an AI
  model. This makes results explainable and reproducible: the same barriers always produce
  the same score.
- The system clearly labels which mode produced a result: `"DEMO MODE"` (deterministic,
  offline) vs a real AI provider, both in the API (`ai_mode` field) and in the UI.

## Privacy

- Documents may contain sensitive organizational information. Samanta AI:
  - Validates file type and size before processing.
  - Sanitizes filenames.
  - Does not execute uploaded files.
  - Avoids logging full document content (only metadata/warnings are logged).
  - Stores only what is needed to redisplay a report (extracted text, score, findings) — no
    personal data about individual end users of the audited service is collected.
- In a production deployment, stored documents/analyses should be given a retention limit
  (e.g., auto-deleted after a configurable period) — this prototype does not implement
  automatic deletion, and that limitation is stated explicitly here.
- The in-app Analyze page includes a privacy notice asking users not to upload documents
  containing other people's personal data.

## Human Oversight

- AI-generated recommendations are explicitly framed as **suggestions for review**, not
  instructions to be applied automatically.
- The README, About page, and Results page all state that a qualified human should review
  findings before an organization changes an official service, notice, or form.
- Samanta AI does not auto-publish, auto-translate, or auto-replace any organization's real
  documents — it only produces a report.

## Limitations

- Automated readability and structure heuristics are a simplification of what makes a
  document genuinely accessible; they cannot fully capture the experience of a real reader.
- The DEMO MODE (mock AI) is a deterministic, rule-based analysis — it is transparent and
  reproducible, but less nuanced than a real LLM.
- The real LLM mode is more nuanced but is still a statistical model and can occasionally
  produce inaccurate or incomplete findings; this is why its output is always validated and,
  if invalid, safely replaced with the demo analysis instead of surfacing broken output.
- Samanta AI does not verify legal or regulatory accessibility compliance (e.g. WCAG
  conformance, government accessibility mandates) — it provides a helpful first-pass signal,
  not a certification.
- The system does not perform real translation into regional languages; it can flag where a
  regional-language version may be needed.

## Bias

- Readability formulas (Flesch Reading Ease / Flesch-Kincaid) were originally developed for
  general English text and may be less accurate for Indian English, code-mixed text, or
  translated/regional-language content.
- LLMs (when used in "llm" mode) may have uneven performance across languages, dialects, and
  writing styles, and may reflect biases present in their training data.
- These limitations are disclosed here and in the in-app About/Responsible AI pages rather
  than hidden.

## Confidence

- Every AI analysis includes a `confidence` value (0.0–1.0).
- The UI displays this confidence alongside the reasoning, and explicitly recommends human
  review rather than presenting findings as guaranteed facts.
- Findings are always labeled with their source category and evidence so a reviewer can
  quickly verify or dismiss them.

## What This System Does Not Do

- It does not diagnose, classify, or label any person.
- It does not claim to guarantee full accessibility.
- It does not replace accessibility experts, legal review, or usability testing with real,
  diverse users.
- It does not claim unsupported accuracy statistics or research findings.
