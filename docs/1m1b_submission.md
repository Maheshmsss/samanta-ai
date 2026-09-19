# 1M1B AI for Sustainability — Final Project Submission

## Title
**Samanta AI — AI-Powered Inclusion & Accessibility Gap Auditor**

## Primary SDG
**SDG 10 — Reduced Inequalities**

## Problem

Public and community service documents — scholarship notices, health advisories, admission
notices — are often written in complicated, formal language, with unclear instructions and
poor visual structure. A person may be fully eligible for a benefit but still fail to access
it simply because the notice describing it is hard to read, understand, or navigate. This is
a real, everyday accessibility problem that affects access to education, healthcare
information, and public services.

## Who Is Affected

**Direct users of Samanta AI (organizations):** government and public-service bodies,
colleges and universities, hospitals, banks and public-facing institutions, NGOs, and
community organizations that publish public notices.

**Indirect beneficiaries (the people those notices are meant to serve):** students, elderly
people, people with disabilities, people with limited digital skills, people who are more
comfortable in a regional language, and people with lower literacy levels.

## Why AI

Manually reviewing every public document for accessibility issues does not scale, and it is
easy for writers to unintentionally use jargon or skip steps they consider obvious. AI can
quickly compute objective readability statistics, spot patterns associated with common
barriers, and suggest simpler alternative phrasing — while a human reviewer stays in control
of any real-world changes.

## Solution

Samanta AI accepts a PDF or pasted text and runs it through a pipeline of deterministic
readability/structure checks plus AI analysis to identify barriers across six categories:
language accessibility, readability, instruction clarity, visual/document accessibility,
digital accessibility, and information completeness. It returns an explainable 0–100 score,
evidence-based findings with recommendations, and plain-language rewrite suggestions for
specific sentences.

## AI Elements

- **NLP**: readability formulas (Flesch Reading Ease, Flesch-Kincaid Grade) and rule-based
  document-structure/instruction-clarity/digital-access detection.
- **LLM**: an optional, provider-neutral, OpenAI-compatible Chat Completions integration that
  produces structured JSON findings.
- **RAG**: a lightweight retrieval step over a local accessibility-guideline knowledge base,
  used to ground recommendations in stated guidance.
- **Classification**: barriers are classified into six defined categories with a severity
  level (low/medium/high).
- **Scoring**: a deterministic, explainable scoring engine (implemented in plain Python, not
  the AI model) converts structured findings into a reproducible 0–100 score.
- **Explainable AI**: every finding includes evidence and a plain-language explanation;
  overall reasoning is always provided alongside the score.
- **Prompt engineering**: the LLM system prompt enforces the "identify barriers in the
  system, not the person" principle and a strict structured-output contract.

## Responsible AI

- **Fairness**: evaluates documents/services, never people.
- **Transparency**: every finding has evidence; the score is deterministic and reproducible.
- **Privacy**: minimal data collection; no personal data about individual end users of the
  audited service; file validation and sanitization.
- **Human oversight**: recommendations require human review before real services are changed.
- **Limitations**: heuristic-based, no true translation, may be less accurate for regional
  language/Indian English text, requires human judgment for final decisions.

## Expected Impact

If organizations use Samanta AI to review notices before publishing them, they may be able
to identify and fix common accessibility barriers (complex language, unclear steps, missing
information) more consistently, potentially making public information easier to access for a
wider range of readers. This is a qualitative expectation; the prototype has not yet been
deployed to measure real-world impact.

## Prototype

A full-stack working prototype: a FastAPI backend implementing the analysis pipeline
described above, backed by SQLite, and a React + Tailwind frontend covering Home, Analyze,
Results, Report, About, and Responsible AI pages. The system runs entirely offline in DEMO
MODE (no API key required) so the complete workflow can always be demonstrated, and can be
switched to a real LLM by setting environment variables.

## Demo Script (Step by Step)

1. Start the backend (`uvicorn app.main:app --reload --port 8000`) and frontend
   (`npm run dev`).
2. Open the app and show the Home page — explain the problem and SDG 10 alignment.
3. Click "Analyze a Document," choose "Paste text," and load the "Complicated notice" sample.
4. Click "Analyze Document" and show the loading state.
5. On the Results page, walk through: the score gauge, the "Why this score?" explanation,
   the barrier summary cards (with severity), and the simplified-language suggestion.
6. Click "View Full Report" to show the printable report format.
7. Go back and analyze the "Simple notice" sample to show a high score by contrast.
8. Visit the About page to explain the AI architecture and SDG alignment.
9. Visit the Responsible AI page to explain fairness, privacy, human oversight, and
   limitations.
10. Mention that the same workflow can run with a real LLM by setting `AI_PROVIDER=llm` and
    an API key in `backend/.env` — no other code changes are needed.

Do not make unsupported numerical impact claims; use qualitative impact statements as above
unless real measured data becomes available.
