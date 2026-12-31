import { useDocumentTitle } from "../hooks/useDocumentTitle";

const sections = [
  {
    title: "Fairness",
    body: "Samanta AI evaluates the SERVICE and DOCUMENT — not the people who use it. It never classifies, scores, or judges individuals based on ability, language, literacy, or any personal characteristic. The scope is deliberately limited to barriers in information design.",
  },
  {
    title: "Transparency and provenance",
    body: "Every barrier finding shows its category, severity, assessment status (observed or inferred), evidence strength, detection method, and supporting Samanta guidance with a version. Each report also records which provider was requested, which provider was actually used, the model name, and whether a deterministic fallback happened and why. The scoring formula is documented and deterministic in Python — never invented by the AI model.",
  },
  {
    title: "Coverage and scoring honesty",
    body: "Twelve registered checks are reported separately from the score. Checks that could not be assessed do not deduct points, and coverage below 70% produces a “Limited assessment” with no numeric score. A perfect score of 100 requires 100% coverage. Self-reported model confidence is not requested and never affects deductions. Documents that are not predominantly English/Latin script are marked not assessed rather than assigned a misleading low score.",
  },
  {
    title: "Privacy and retention",
    body: "Reports are anonymous with no accounts and no public listing. A one-time high-entropy access key is returned when a report is created; the server stores only its SHA-256 hash and requires it for reading, improving, or deleting a report. Extracted text, findings, and the preview are stored only to redisplay the report, and expire after 24 hours by default. Reports can be deleted explicitly at any time. The browser keeps the key and non-sensitive report metadata in local storage so the report page survives a refresh; clearing browser storage removes access. Server logs avoid document content, and privacy-safe LangSmith tracing, when enabled, is forced to hide inputs and outputs and only records whitelisted operational metadata.",
  },
  {
    title: "Human oversight",
    body: "AI-generated recommendations and fact-checked improvement suggestions must be reviewed by a qualified person before an organization changes an official service, notice, or form. Samanta AI is a first-pass screening tool, not an automated decision-maker, and it never edits or replaces the original document automatically.",
  },
  {
    title: "Improvement assistant",
    body: "Improvement suggestions rewrite only a selected excerpt using transparent rule-based phrase replacements and sentence splitting. The backend extracts dates, numbers, email addresses, phone numbers, URLs, and currency amounts from the excerpt and checks that they still appear in the suggestion. If preservation cannot be verified, or the finding is about missing information that only a human can author, the suggestion is flagged for human review. The original report and document are unchanged.",
  },
  {
    title: "Limitations and bias",
    body: "The twelve checks are deterministic heuristics, not a complete accessibility audit. Readability formulas were designed for general English and may be less accurate for Indian English, code-mixed text, or regional languages. Language models may perform unevenly across languages, dialects, and writing styles and may reflect biases from their training data. Model findings are validated against the strict schema and quoted evidence is checked against the document, but semantic errors are still possible. Samanta guidance is original guidance, not legal advice or WCAG certification.",
  },
  {
    title: "What this system does not do",
    body: "It does not translate documents, diagnose or label people, guarantee legal or WCAG compliance, collect demographic data about readers, publish reports publicly, or replace usability testing with real, diverse users.",
  },
];

export default function ResponsibleAI() {
  useDocumentTitle("Responsible AI");
  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <h1 className="mb-2 text-3xl font-bold text-slate-900">Responsible AI</h1>
      <p className="mb-8 text-slate-700">
        Samanta AI is built around one principle: identify barriers in the system, never judge
        the people affected by them. Here is how that shows up in the design.
      </p>

      <div className="grid gap-4">
        {sections.map((section) => (
          <section
            key={section.title}
            className="rounded-xl border border-slate-200 bg-white p-5"
          >
            <h2 className="mb-1 font-semibold text-slate-900">{section.title}</h2>
            <p className="text-sm leading-relaxed text-slate-700">{section.body}</p>
          </section>
        ))}
      </div>
    </div>
  );
}
