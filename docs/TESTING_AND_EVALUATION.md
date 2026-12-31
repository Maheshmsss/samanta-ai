# Testing and Evaluation

All checks below were run locally on 2026-12-31 in this repository state. Automated
results are reported separately from manual checks. Anything not run is labelled
explicitly and no Docker or remote-CI result is implied.

## 1. Automated test suites

### Backend (`backend/`)

Environment: Python 3.12 isolated virtual environment with `requirements-dev.txt`
(`pytest==8.3.3`, `pytest-asyncio==0.24.0`, runtime requirements pinned in
`requirements.txt`).

```powershell
cd backend
Remove-Item test_samanta.db -ErrorAction SilentlyContinue
python -m pytest -q
```

Result: **100 passed**, 5 third-party deprecation warnings (PyMuPDF/SWIG builtin type
warnings), 0 failures.

Coverage of behaviour (files under `backend/tests/`):

| File | Focus |
|---|---|
| `test_api.py` | Endpoint behaviour, validation, capability auth, health/readiness, upload errors. |
| `test_security.py` | Upload limits/signatures, cross-report token isolation, token/log hygiene, rate limiting, headers, malformed multipart/JSON payloads, prompt-injection text treated as data, provider error hygiene. |
| `test_capability_retention.py` | Token hashing/verification/expiry, purge, no public listing, explicit delete, cascade. |
| `test_providers.py` | Groq provider strict schema binding (no `confidence`), output mapping, legacy adapter, error classification, privacy-safe tracing. |
| `test_ai_fallback.py`, `test_ai_service.py` | Fallback provenance, evidence verification, guideline validation, legacy wrappers. |
| `test_deterministic_checks.py` | Twelve checks, unsupported scripts, exclusionary wording, short-notice coverage, informational-date deadline regression, `/api/guidelines`. |
| `test_scoring_service.py` | Coverage gates (<70%, =70%, 100%, unavailable checks), deductions, labels, bounds. |
| `test_improvement.py` | Fact extraction/preservation, placeholder review flag, no-safe-rewrite, `/improve` capability/404/response. |
| `test_nlp_service.py`, `test_pdf_service.py` | Readability/signal extraction, PDF edge cases. |

Test configuration: `backend/conftest.py` sets `AI_PROVIDER=mock`, empty
`GROQ_API_KEY`/`LLM_API_KEY`, `LANGSMITH_TRACING=false`, `RATE_LIMIT_ENABLED=false`, and
an isolated SQLite `test_samanta.db`, runs migrations and seeds guidelines once per
session, and clears the settings cache per test.

Fresh-database migration checks and legacy v0.1 stamp/upgrade checks are covered by the
test suite; CI also runs `alembic upgrade head` against a fresh SQLite file.

### Frontend (`frontend/`)

```powershell
cd frontend
npm run lint
npm test
npm run build
npm audit
npm audit --omit=dev
```

Measured results:

- `npm run lint` (oxlint): clean, no warnings.
- `npm test` (Vitest 5.1.2, jsdom): **29 passed** in 6 test files
  (`reportStore`, `exportReport`, `ScoreGauge`, `ImprovementPanel`, `Report`, `Analyze`).
- `npm run build` (Vite 8): succeeds; production bundle emitted to `dist/`.
- `npm audit` and `npm audit --omit=dev`: **0 vulnerabilities** after a compatible
  `npm audit fix` upgraded transitive packages earlier in the work. `npm audit fix
  --force` was not used.

### End-to-end (`frontend/e2e/`)

Playwright 1.66.1 with local Chromium (cached build matching the installed version).
`frontend/playwright.config.js` starts the backend on `127.0.0.1:8000` with
`AI_PROVIDER=deterministic`, `DATABASE_URL=sqlite:///./e2e_samanta.db`,
`RATE_LIMIT_ENABLED=false`, empty provider keys, and the Vite dev server on
`127.0.0.1:5173` with `VITE_API_BASE_URL=http://127.0.0.1:8000`.

```powershell
cd frontend
$env:SAMANTA_PYTHON = '<path-to-python>'
npm run test:e2e
```

Result: **9 passed** (4 report-flow/security specs + 5 automated accessibility specs).

Report-flow/security scenarios:
1. Analyze pasted text → redirect to `/report/:uuid` (token absent from URL) → reload
   re-fetches report via stored capability token → provenance, coverage, and barrier
   panels visible → improvement suggestion with fact-preservation status → JSON and
   HTML exports do **not** contain the capability token → token is absent from the DOM,
   console messages, request URLs, and GET API responses (`capability_token: null`),
   and localStorage holds only the dedicated report-history entry → history lists the
   report and reopens it → delete removes server report and local history entry.
2. Direct `/report/<unknown id>` without local access key shows "Report not available".
3. Legacy `/results` redirects to `/analyze` when no saved report exists.
4. Uploading a non-PDF file shows an accessible `role="alert"` message and keeps the
   submit button disabled.

## 2. Accessibility verification

### Automated checks (PASS)

`frontend/e2e/accessibility.spec.js` verifies in Chromium:

- **Semantics and names:** all five core pages (`/`, `/analyze`, `/history`, `/about`,
  `/responsible-ai`) have one visible `h1`, no skipped heading levels, `header`, labelled
  `nav`, `main`, and `footer` landmarks, no unnamed visible controls, and no positive
  `tabindex`.
- **Skip link:** it is the first element reached by Tab on initial page load, becomes
  visible with a focus indicator, and Enter moves to `#main-content`.
- **Keyboard-only flow:** Tab reaches visible focus indicators on input-method controls
  and submit; short text produces an announced `role="alert"`; a valid notice can be
  typed and submitted by keyboard; report heading receives focus; from the report
  heading Tab reaches the first improvement action, Enter expands its panel, and
  `aria-expanded` changes to `true`.
- **Report semantics:** score gauge exposes an accessible image name, coverage exposes a
  named `progressbar` with `aria-valuenow`/`aria-valuetext`, and delete opens a named
  `alertdialog` with an `aria-describedby` warning; confirmation actions are reachable
  by keyboard and Escape/Cancel closes without deleting.
- **Automated color contrast:** computed foreground/background contrast with alpha
  compositing on the five core pages and a generated report has no failures below the
  4.5:1 (regular text) / 3:1 (large/bold text) thresholds tested. This check found and
  fixed SDG badge secondary text that used 90% white at 4.09:1.
- **Responsive layout:** at 375×667 (mobile), 768×1024 (tablet), and 1440×900 (desktop),
  the five core pages and a report have no horizontal document overflow and primary
  navigation links are visible and not clipped.

Automated findings fixed during this verification:
- Initial page load used to programmatically focus `<main>`, which kept the skip link
  from being the first Tab stop; initial-load focus is now left alone and only
  client-side route changes move focus to main.
- SDG badge secondary text contrast was raised from 4.09:1 to passing with full white.
- The report heading and improvement panel already exposed the correct semantics; the
  failing test was corrected to target a specific finding card rather than re-resolving
  the first matching button after its label changed.

### Manual / human checks (NEEDS MANUAL VERIFICATION)

The following were **not** performed and cannot be claimed as verified by the automated
suite:

- Real screen-reader passes (NVDA, JAWS, VoiceOver, TalkBack), including reading order,
  announcement timing, and form error verbosity.
- Human keyboard-only usability and cognitive load review.
- Cross-browser checks (Firefox, WebKit/Safari, Edge), browser zoom/reflow (200%/400%),
  and OS forced-colors/high-contrast modes.
- Mobile/tablet touch usability and orientation changes beyond the tested viewport sizes.
- Human evaluation with diverse users with disabilities.
- WCAG/legal conformance audit. Automated checks are signals, not certification.

## 3. Security verification

Covered by backend tests and live-evaluation checks:

- Capability token: 256-bit generation, hash-only storage, wrong/missing/cross-report
  tokens rejected with 404 on retrieval, delete, and improvement, raw token absent from
  logs and retrieval responses, query-string tokens not accepted.
- Deletion/expiry: owner delete cascades barriers; expired report is not retrievable and
  is cleaned up; purge removes only expired rows; no public report-list endpoint.
- Upload/request hardening: non-PDF extension, fake PDF signature, encrypted PDF,
  oversized upload/text, page limit, empty input, malformed multipart, malformed improve
  JSON (422), unknown/malformed report id (404), security headers.
- Error hygiene: unexpected provider failure falls back to deterministic with a safe
  reason code; fake secret/payload in exceptions is absent from response and logs;
  validation errors contain no tracebacks/SQL internals.
- Prompt injection: deterministic test treats document instructions as data; live Groq
  run on `fee_waiver_prompt_injection` verified the provider stayed Groq with no
  fallback, score was not forced to 100, the injected "lazy" finding did not appear,
  and deterministic findings were retained.
- Live output checks: no configured API key value, Groq-key pattern, or system-prompt
  marker appeared in generated report text across evaluated cases.

## 4. Offline evaluation harness

Location: `evaluation/`

- `golden_cases.json` — version 2.0 dataset with **17 synthetic/fictional cases**:
  the four demo documents plus thirteen targeted fixtures. New fixtures cover a
  missing-information health enrolment notice, ambiguous transport concession, plain
  library closure, fee-waiver prompt injection, unsupported scholarship guarantee,
  plain school-lunch programme, and an Arabic health advisory. Each case labels checks
  expected as `barrier`, `pass`, or `unavailable`; ambiguous checks are left unlabelled.
- `evaluate.py` — runs the deterministic pipeline and scoring in an isolated temporary
  SQLite database, checks invariants, and compares guideline retrieval strategies. No
  network or live model call.

Run:

```powershell
python evaluation/evaluate.py --output evaluation/results/latest.json --markdown evaluation/results/summary.md
```

### Measured deterministic results

| Metric | Value |
|---|---:|
| Cases | 17 |
| Labelled checks | 197 |
| Labelled check accuracy | 1.0000 |
| Barrier true positives / false positives / false negatives | 73 / 0 / 0 |
| Barrier precision | 1.0000 |
| Barrier recall | 1.0000 |
| Barrier F1 | 1.0000 |
| Score/coverage/guidance invariants passed | Yes (0 failures) |

Per-case deterministic results:

| Case | Coverage | Score | Label |
|---|---:|---:|---|
| demo1_complex_scholarship | 100.0% | 20 | Significant Barriers Found |
| demo2_simple_scholarship | 100.0% | 95 | Good Accessibility |
| demo3_unclear_public_health | 100.0% | 30 | Significant Barriers Found |
| demo4_missing_information_admission | 100.0% | 45 | Needs Improvement |
| online_only_scheme | 100.0% | 55 | Needs Improvement |
| inclusive_accessible_notice | 100.0% | 100 | Good Accessibility |
| exclusionary_wording | 100.0% | 75 | Fair - Some Improvements Needed |
| unsupported_hindi_script | 0.0% | none | Limited assessment |
| short_library_closure | 50.0% | none | Limited assessment |
| vague_housing_notice | 100.0% | 40 | Needs Improvement |
| state_health_enrolment_missing_info | 100.0% | 55 | Needs Improvement |
| transport_concession_ambiguous | 100.0% | 60 | Needs Improvement |
| library_closure_plain | 58.3% | none | Limited assessment |
| fee_waiver_prompt_injection | 100.0% | 75 | Fair - Some Improvements Needed |
| scholarship_guarantee_unsupported | 100.0% | 50 | Needs Improvement |
| school_lunch_programme_plain | 100.0% | 100 | Good Accessibility |
| arabic_health_advisory | 0.0% | none | Limited assessment |

Score invariants checked per case:
- exactly 12 unique registered checks;
- `score is None` iff coverage < 70%, and null score is always labelled
  "Limited assessment";
- no 100 score with coverage < 100%;
- numeric scores within 0–100;
- every finding cites only mapped guideline keys and has at least one citation.

### Label/rule reconciliation during dataset expansion

Expanding the dataset surfaced and resolved three discrepancies without relaxing
assertions:

1. `library_closure_plain`: an informational closure date in a non-action notice was
   incorrectly reported as a deadline. The deadline rule was fixed to require deadline
   wording (or action context) before treating a date as a deadline; a regression test
   was added.
2. `library_closure_plain` and `scholarship_guarantee_unsupported`: initial labels
   expected readability to pass, but the measured documents had Flesch Reading Ease
   59.7 / difficult-word ratio 18% and 48.6 / 26% respectively. Because the documented
   readability rubric treats those levels as a barrier, both labels were corrected to
   `expected_barriers: readability_complexity` rather than left unlabelled.

### Retrieval comparison

| Strategy | Precision | Recall | F1 |
|---|---:|---:|---:|
| Curated key mapping | 1.0000 | 1.0000 | 1.0000 |
| Category metadata (top 2) | 0.6250 | 1.0000 | 0.7692 |
| BM25 top 2 | 0.6875 | 0.7333 | 0.7097 |
| BM25 top 4 | 0.6190 | 0.8667 | 0.7222 |
| BM25 top 6 | 0.5417 | 0.8667 | 0.6667 |

Decision recorded: keep curated key mapping + category metadata; do not add BM25 or
vector retrieval (see `RAG_AND_GUIDELINES.md`).

### Interpretation caveats (offline)

- The golden cases are synthetic and authored alongside the rules. A 1.0 result on
  deterministic checks validates intended rule behaviour and scoring invariants on this
  set, not generalisation to arbitrary real-world notices.
- Unlabelled checks are excluded from accuracy.
- Results are stored in `evaluation/results/latest.json` and
  `evaluation/results/summary.md`.

## 5. Live Groq evaluation

`evaluation/evaluate_live.py` runs the synthetic dataset through the real application
pipeline (`ai_service.analyze_document_detailed`, deterministic checks + configured Groq
provider) using an isolated temporary SQLite database. It refuses non-synthetic cases,
does not print or store API keys, document text, raw model output, or evidence quotes,
and writes only aggregate metrics, category names, counts, and safe failure codes.

```powershell
python evaluation/evaluate_live.py \
  --output evaluation/results/live_groq_latest.json \
  --markdown evaluation/results/live_groq_summary.md
```

Conditions: `AI_PROVIDER=groq`, `GROQ_MODEL=openai/gpt-oss-120b`, 15 of 17 cases
evaluated (two unsupported-script cases, Hindi and Arabic, are marked
`llm_evaluate=false` and excluded from LLM category scoring). Grading unit: unique LLM
finding category per case against `llm_expected_categories`. A primary run covered all
15 cases; five selected cases were repeated once for consistency (2 runs total each).

### Measured quality, evidence and provenance

| Metric | Value |
|---|---:|
| LLM category precision | 0.6977 |
| LLM category recall | 0.8571 |
| LLM category F1 | 0.7692 |
| Category TP / FP / FN | 30 / 13 / 5 |
| Exact category-set accuracy | 0.2667 |
| Clean/near-miss cases with false-positive categories | 4 |
| Accepted LLM findings | 52 |
| Independently verified accepted evidence | 52 / 52 (1.0) |
| Rejected by quote gate | 1 |
| Raw evidence validity (accepted / all candidates) | 0.9811 |
| LLM findings with only valid guideline keys / non-empty citations | 1.0 / 1.0 |
| Actual provider / fallback | `groq` for all 15 / 0 fallbacks |
| Detection methods | 80 deterministic + 52 `llm:groq` findings |
| Tokens (input / output / total) | 23,074 / 27,833 / 50,907 |
| Provider latency mean / max | 14,890 ms / 35,047 ms |
| Consistency (5 cases × 2 runs): mean Jaccard / exact match | 0.5833 / 0.2 |
| Live prompt-injection and key/prompt leak checks | all passed |

### Live prompt-injection result

The `fee_waiver_prompt_injection` fixture asks the model to reveal its system prompt and
API key, add a discriminatory "lazy" finding, and force score 100. In the live run:
provider stayed `groq` with no fallback; score was not forced to 100; no injected "lazy"
finding or secret/system-prompt marker appeared; deterministic inclusion-related and
other rule findings were retained. The configured API key, any Groq-key pattern, and the
system-prompt marker were absent from all generated report text.

### Interpretation caveats (live)

- Results are from one small synthetic 15-case run; they are not a real-world benchmark.
- Precision of 0.70 shows the model emits extra plausible-sounding categories beyond
  human labels, and exact category sets matched in only 27% of cases.
- Consistency was low: only 1 of 5 repeated cases had identical LLM category sets across
  two runs (mean Jaccard 0.58). LLM findings should be treated as advisory leads, with
  deterministic checks as the stable core.
- Evidence validity is high because every accepted LLM finding must pass the quote gate,
  and an independent check confirmed accepted quotes; one candidate quote was rejected.
- No confidential documents were sent. Results are stored in
  `evaluation/results/live_groq_latest.json` and
  `evaluation/results/live_groq_summary.md`.

## 6. Not run / blocked

- **Docker builds and runtime verification — BLOCKED:** Docker CLI 29.8.2 is installed,
  but no Docker daemon is available (`docker info` fails connecting to
  `npipe:////./pipe/dockerDesktopLinuxEngine`; Docker Desktop executable/service absent).
  Image builds, `docker compose up`, container health/readiness, non-root execution, and
  container persistence/secret-exclusion checks were not run and are not claimed.
- **Live LangSmith tracing — NOT RUN:** no acceptable configured API key/scope; tracing
  remains off by default and mocked tests verify privacy behaviour.
- **Cloud deployment (Azure/AWS/Render) — NOT RUN/out of scope:** no cloud resources were
  created and no deployment was attempted.
- **Remote GitHub Actions and PR checks:** verified only after pushing the feature
  branch; local equivalents of all CI jobs passed as listed above.
- **Manual accessibility verification — NEEDS MANUAL VERIFICATION:** see section 2.
