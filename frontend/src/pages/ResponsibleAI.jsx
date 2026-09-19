const sections = [
  {
    title: "Fairness",
    body: "Samanta AI evaluates the SERVICE and DOCUMENT — not the people who use it. It never classifies, scores, or judges individuals based on ability, language, literacy, or any personal characteristic. The scope is deliberately limited to barriers in information design.",
  },
  {
    title: "Transparency",
    body: "Every barrier finding includes evidence from the document and a plain explanation of why it was flagged. The final accessibility score is always calculated with a documented, deterministic formula in Python — never invented by the AI model — so results are explainable and reproducible.",
  },
  {
    title: "Privacy",
    body: "Documents may contain sensitive information. Samanta AI stores only what is needed to show a report (extracted text, score, and findings) and does not collect information about individual end users of the audited service. In a production deployment, stored documents should be time-limited or deleted after the report is generated.",
  },
  {
    title: "Human Oversight",
    body: "AI-generated recommendations must be reviewed by a qualified person before an organization changes an official service, notice, or form. Samanta AI is a first-pass screening tool, not an automated decision-maker.",
  },
  {
    title: "Limitations",
    body: "Automated readability and structure checks cannot fully capture how accessible a document is to every real person. The system may miss issues that only appear through user testing (for example, with screen reader users, people with cognitive disabilities, or speakers of specific regional languages). It cannot guarantee legal or regulatory accessibility compliance.",
  },
  {
    title: "Bias",
    body: "Language models may perform differently across languages, dialects, and writing styles, and may be less reliable for non-English or code-mixed text. Deterministic readability formulas were originally designed for English and may not translate perfectly to Indian English or regional-language documents.",
  },
  {
    title: "Confidence",
    body: "AI findings include a confidence value and are labeled as assessments, not absolute facts. Low-confidence or uncertain findings should be treated as suggestions for human review rather than definitive conclusions.",
  },
];

export default function ResponsibleAI() {
  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-12">
      <h1 className="text-3xl font-bold text-slate-900 mb-2">Responsible AI</h1>
      <p className="text-slate-600 mb-8">
        Samanta AI is built around one principle: identify barriers in the system, never judge
        the people affected by them. Here's how that shows up in the design.
      </p>

      <div className="grid gap-4">
        {sections.map((s) => (
          <div key={s.title} className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="font-semibold text-slate-900 mb-1">{s.title}</h2>
            <p className="text-sm text-slate-600 leading-relaxed">{s.body}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
