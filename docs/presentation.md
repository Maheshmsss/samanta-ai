# Presentation — Samanta AI (10–12 Slides)

Use simple language. Each slide below is a suggested title + bullet content for a slide deck.

---

### Slide 1 — Title
**Samanta AI**
AI-Powered Inclusion & Accessibility Gap Auditor
[Your Name] · [Your College] · 1M1B AI for Sustainability Internship
SDG 10 — Reduced Inequalities

---

### Slide 2 — The Problem
- Public notices (scholarships, health advisories, admissions) are often hard to understand.
- Complicated language, unclear steps, poor structure.
- People may be eligible for a service but still can't use it.

---

### Slide 3 — Who Is Affected?
- Students trying to apply for scholarships
- Elderly people reading health notices
- People who prefer regional languages
- People with disabilities or limited digital skills
- People with lower literacy levels

---

### Slide 4 — Why Current Information Creates Barriers
- Formal/legal words like "shall," "requisite," "stipulated"
- Long, complex sentences
- No clear list of steps or deadline
- No headings — just a wall of text
- "Apply online" with no alternative for people who can't use a website

---

### Slide 5 — Our Solution
- Samanta AI reads a document (PDF or text)
- Finds barriers in 6 categories
- Gives a 0–100 accessibility score
- Explains why, and suggests simpler wording
- Rule: "Do not judge people. Identify barriers in the system."

---

### Slide 6 — How AI Works
- Step 1: Deterministic readability & structure checks (always available, free)
- Step 2: AI analysis produces structured findings (barriers, suggestions)
- Step 3: Relevant accessibility guidance is retrieved (RAG) to support recommendations
- Step 4: Python calculates the final score from the findings (never guessed by AI)

---

### Slide 7 — System Architecture
```
PDF/Text → Extraction → NLP checks → AI analysis → RAG guidance
   → Explainable scoring → Report (score, barriers, recommendations)
```
Frontend: React + Tailwind. Backend: FastAPI + SQLite.

---

### Slide 8 — Demo / Results
- Show a complicated notice → low score, several barriers found
- Show a simple, well-written notice → high score
- Show the simplified-language suggestion side-by-side

---

### Slide 9 — Responsible AI
- Fairness: evaluates documents, not people
- Transparency: every finding has evidence; score is calculated the same way every time
- Privacy: minimal data stored, no personal data about end users
- Human oversight: a person must review before changing a real document
- Limitations: not a guarantee of accessibility; needs human judgment

---

### Slide 10 — Expected Impact
- Helps organizations spot and fix accessibility barriers before publishing
- Could make scholarships, health information, and admissions easier to access
- Impact described qualitatively — no overstated numbers or unverified claims

---

### Slide 11 — Limitations & Future Scope
- Current limitations: no real translation, heuristic-based checks, small guideline database
- Future: regional-language support, larger knowledge base with vector search, organization
  dashboards, integration with real accessibility testing

---

### Slide 12 — Conclusion
- Samanta AI shows how AI can support inclusion — not by judging people, but by improving
  the systems and documents that are supposed to serve them.
- Aligned with SDG 10 (and supports SDG 4 and SDG 16).
- Thank you.
