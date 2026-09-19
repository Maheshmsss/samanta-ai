# API Documentation

Base URL (local development): `http://localhost:8000`

Full interactive/auto-generated documentation is available at `/docs` (Swagger UI) and
`/redoc` while the backend is running.

## `GET /api/health`

Health check and current AI mode.

**Response 200**
```json
{ "status": "ok", "ai_provider": "mock", "demo_mode": true }
```

## `GET /api/guidelines`

Returns the local accessibility guideline knowledge base used for RAG-based recommendations.

**Response 200**
```json
[
  {
    "id": "...",
    "category": "readability",
    "title": "Keep sentences short",
    "content": "...",
    "source": "..."
  }
]
```

## `POST /api/analyze`

Analyze a document. Accepts `multipart/form-data` with **either**:
- `file`: a PDF file (`.pdf`, max size set by `MAX_UPLOAD_SIZE_MB`, default 10MB), **or**
- `text`: raw text of the document to analyze

**Response 200** — `AnalysisResponse`
```json
{
  "analysis_id": "uuid",
  "filename": "notice.pdf",
  "input_type": "pdf",
  "score": 58,
  "score_label": "Needs Improvement",
  "summary": "...",
  "overall_reasoning": "...",
  "confidence": 0.7,
  "ai_mode": "mock",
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
  "extracted_text_preview": "...",
  "created_at": "2026-01-01T12:00:00"
}
```

**Error responses**
| Status | Cause |
|---|---|
| 400 | No file/text provided, empty text, text too short, unsupported file type, file too large, unreadable/scanned PDF |
| 500 | Unexpected server error during analysis (rare; AI failures are handled gracefully and do not normally reach this) |

## `GET /api/analysis/{analysis_id}`

Retrieve a previously computed analysis by ID.

**Response 200** — same shape as `POST /api/analyze`
**Response 404** — analysis not found
