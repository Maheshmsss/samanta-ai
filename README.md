# Samanta AI

**AI-Powered Inclusion & Accessibility Gap Auditor**

> "Do not judge people. Identify barriers in the system."

A 1M1B "AI for Sustainability" Virtual Internship final project prototype.

---

## 1. Problem

Public and community service documents — scholarship notices, health advisories, admission
notices — are often written in complicated language, with unclear instructions and poor
structure. A student may technically be eligible for a scholarship but still struggle to
understand the notice or complete the application because of the way it is written.

This especially affects:
- People with lower literacy levels
- People who prefer regional languages
- Elderly users
- People with disabilities
- People with limited digital access or skills

## 2. Solution

Samanta AI analyzes a document (PDF or pasted text) and identifies **barriers in the
document/service**, not in the reader. It checks six categories — language accessibility,
readability, instruction clarity, visual/document accessibility, digital accessibility, and
information completeness — and produces an explainable accessibility score, evidence-based
findings, and plain-language rewrite suggestions.

## 3. Why AI?

Manually auditing every public notice for accessibility barriers does not scale. AI can:
- Quickly compute objective readability statistics
- Flag likely language/instruction/structure issues based on patterns
- Suggest simpler phrasing
- Explain its reasoning with evidence, so a human reviewer can quickly verify findings

Samanta AI deliberately keeps AI in an *assistive* role — findings are recommendations, and
the final score is always calculated deterministically (see [docs/architecture.md](docs/architecture.md)).

## 4. SDG Alignment

- **Primary: SDG 10 — Reduced Inequalities**
- Secondary: SDG 4 — Quality Education, SDG 16 — Peace, Justice and Strong Institutions

## 5. Features

- Upload a PDF or paste text for analysis
- Six-category barrier detection with severity and evidence
- Explainable 0–100 accessibility score, calculated deterministically
- Plain-language simplification suggestions
- Lightweight RAG: recommendations grounded in a local accessibility-guideline knowledge base
- Works fully offline in **DEMO MODE** (no API key needed) or with a real LLM
- Full report view with print/download
- Responsible AI page with fairness, privacy, transparency, and limitations

## 6. Architecture

See [docs/architecture.md](docs/architecture.md) for the full pipeline diagram and design notes.

```
Frontend (React + Vite + Tailwind)
        │  REST (fetch)
        ▼
Backend (FastAPI)
  ├─ PDF/Text extraction (PyMuPDF)
  ├─ Deterministic NLP/readability checks
  ├─ AI service (mock demo OR real LLM, OpenAI-compatible)
  ├─ RAG guideline retrieval (local JSON knowledge base)
  ├─ Explainable scoring engine (pure Python)
  └─ SQLite database (SQLAlchemy)
```

## 7. Technology Stack

**Frontend:** React, Vite, Tailwind CSS, react-router-dom
**Backend:** Python, FastAPI, Pydantic, SQLAlchemy
**AI:** Provider-neutral abstraction; OpenAI-compatible Chat Completions API; deterministic
mock provider for demo mode
**Document processing:** PyMuPDF
**Database:** SQLite
**Testing:** pytest (backend)

## 8. Installation

### Prerequisites
- Python 3.10+
- Node.js 18+

### Backend setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

### Frontend setup

```bash
cd frontend
npm install
cp .env.example .env
```

## 9. Environment Variables

### backend/.env

| Variable | Description | Default |
|---|---|---|
| `AI_PROVIDER` | `mock` (offline demo) or `llm` (real API) | `mock` |
| `LLM_API_KEY` | API key for the LLM provider (only needed if `AI_PROVIDER=llm`) | *(empty)* |
| `LLM_API_BASE_URL` | Base URL of an OpenAI-compatible API | `https://api.openai.com/v1` |
| `LLM_MODEL` | Model name to call | `gpt-4o-mini` |
| `LLM_TIMEOUT_SECONDS` | Timeout for LLM calls | `30` |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./samanta.db` |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `MAX_UPLOAD_SIZE_MB` | Max PDF upload size | `10` |

### frontend/.env

| Variable | Description | Default |
|---|---|---|
| `VITE_API_BASE_URL` | Backend base URL | `http://localhost:8000` |

**Never commit your real `.env` file.** Only `.env.example` files are committed.

## 10. How to Run the Backend

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

- API root: http://localhost:8000
- Interactive API docs (Swagger): http://localhost:8000/docs
- Health check: http://localhost:8000/api/health

## 11. How to Run the Frontend

```bash
cd frontend
npm run dev
```

- App: http://localhost:5173

Run both backend and frontend at the same time (in two terminals) for the full app.

## 12. Demo Mode

By default, `AI_PROVIDER=mock` in `backend/.env`, so the whole application works **without
any API key and at no cost**. Analysis is performed using deterministic readability formulas
and rule-based document-structure checks. Results generated this way are clearly labeled
**"DEMO MODE"** in the UI and in the API response (`ai_mode: "mock"`).

## 13. Real AI Mode

To use a real LLM:

1. Get an API key from an OpenAI-compatible provider.
2. In `backend/.env`, set:
   ```
   AI_PROVIDER=llm
   LLM_API_KEY=your-key-here
   LLM_API_BASE_URL=https://api.openai.com/v1
   LLM_MODEL=gpt-4o-mini
   ```
3. Restart the backend.

If the LLM call fails or returns invalid JSON, Samanta AI automatically and safely falls
back to the offline demo analysis rather than crashing — see `backend/app/services/ai_service.py`.

## 14. API Documentation

Full interactive documentation is auto-generated by FastAPI at `/docs` once the backend is
running. See also [docs/api.md](docs/api.md) for a written summary. Main endpoints:

- `POST /api/analyze` — analyze a PDF file or pasted text
- `GET /api/analysis/{analysis_id}` — retrieve a previous analysis
- `GET /api/health` — health check + current AI mode
- `GET /api/guidelines` — list the local accessibility guideline knowledge base

## 15. Testing

```bash
cd backend
source venv/bin/activate
pytest -v
```

33 tests cover PDF extraction, readability/NLP checks, scoring logic, AI schema validation,
malformed-LLM-response fallback, and the full API (including error handling for empty input,
invalid files, oversized files, and demo mode).

## 16. Responsible AI

Samanta AI is designed to evaluate documents and services, never people. See
[docs/responsible_ai.md](docs/responsible_ai.md) and the in-app **Responsible AI** page for
details on fairness, transparency, privacy, human oversight, limitations, bias, and
confidence handling.

## 17. Privacy

- Uploaded documents are processed to extract text and generate a report.
- Extracted text and findings are stored in a local SQLite database so a report can be
  re-viewed during the demo. No information about individual end users of the audited
  service is collected.
- Do not upload documents containing other people's personal data into this prototype.
- File type and size are validated; filenames are sanitized; uploaded files are never executed.

## 18. Limitations

- Automated readability/structure checks are heuristics, not a guarantee of accessibility.
- The mock/demo analysis does not understand deep semantic meaning — only patterns and
  statistics. Real LLM mode is more nuanced but still requires human review.
- Readability formulas (Flesch) were designed for English and may be less accurate for
  Indian English or code-mixed/regional-language text.
- This prototype does not perform actual language translation.
- This tool does not replace accessibility experts, legal compliance review, or testing with
  real users with disabilities.

## 19. Future Improvements

- Real regional-language translation and multilingual document analysis
- Upgrade RAG retrieval from keyword-based to embeddings/vector search
- User accounts and organization dashboards to track improvement over time
- Screen-reader compatibility testing integration
- Batch analysis of multiple documents
- Export to accessible formats (e.g. tagged PDF)

## 20. Project Screenshots

*(Add screenshots here after running the app locally: Home, Analyze, Results, Report, About, Responsible AI pages.)*

## 21. Demo Instructions

See [docs/demo_script.md](docs/demo_script.md) for a full 5-minute walkthrough script, and
`data/demo_documents/` for four ready-to-use fictional sample notices covering a range of
accessibility scores.

Quick demo:
1. Start both backend and frontend (see sections 10–11).
2. Open http://localhost:5173 and click **Analyze a Document**.
3. Click **Paste text**, then use one of the "Try a sample" buttons, or paste text from
   `data/demo_documents/demo1_complicated_scholarship_notice.txt`.
4. Click **Analyze Document** and review the score, barriers, and suggestions.
5. Click **View Full Report** to see the printable report.

## Project Structure

```
samanta-ai/
├── frontend/            React + Vite + Tailwind app
├── backend/              FastAPI app, services, tests
├── data/
│   ├── demo_documents/   Fictional sample notices
│   └── guidelines/       Local accessibility guideline knowledge base (RAG source)
├── docs/                 Architecture, Responsible AI, project report, 1M1B docs
├── README.md
└── .gitignore
```
