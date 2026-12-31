import SDGBadge from "../components/SDGBadge";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

export default function About() {
  useDocumentTitle("About");
  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <h1 className="mb-2 text-3xl font-bold text-slate-900">About Samanta AI</h1>
      <p className="mb-8 text-slate-700">
        An explainable accessibility audit platform for public and community service
        documents, built around one principle: identify barriers in the document, never judge
        the people who read it.
      </p>

      <section className="mb-8">
        <h2 className="mb-2 text-xl font-bold text-slate-900">The problem</h2>
        <p className="text-sm leading-relaxed text-slate-700">
          Public notices — scholarship announcements, health advisories, admission notices —
          are often written in complicated, formal language with unclear instructions and
          poor structure. A student may technically be eligible for a scholarship but still
          struggle to understand the notice or complete the application. This especially
          affects people with limited literacy, people who prefer regional languages, elderly
          users, people with disabilities, and people with limited digital access.
        </p>
      </section>

      <section className="mb-8">
        <h2 className="mb-2 text-xl font-bold text-slate-900">The solution</h2>
        <p className="text-sm leading-relaxed text-slate-700">
          Samanta AI analyzes a public-service document (PDF or pasted text) and checks it
          across six barrier categories using twelve registered checks: readability
          complexity, language clarity, headings and structure, lists and instructions,
          eligibility, required documents, deadlines, contact information, application
          steps, alternative access methods, digital accessibility indicators, and
          inclusion-related wording. It reports assessment coverage separately, issues a
          score only when coverage is at least 70% (otherwise “Limited assessment”), records
          exactly which AI provider produced the result, and attaches versioned Samanta
          guidance to findings where relevant.
        </p>
      </section>

      <section className="mb-8">
        <h2 className="mb-2 text-xl font-bold text-slate-900">How the AI is used</h2>
        <ul className="list-disc space-y-1 pl-5 text-sm leading-relaxed text-slate-700">
          <li>
            <strong>Deterministic checks:</strong> readability formulas (Flesch Reading Ease
            / Flesch-Kincaid) and document-structure heuristics in Python. These always run
            and never require an API key.
          </li>
          <li>
            <strong>Optional AI findings:</strong> Groq is the primary provider via the
            current <code>langchain-groq</code> integration, using a strict JSON schema. A
            legacy OpenAI-compatible adapter is kept for existing deployments, and offline
            deterministic mode is available by configuration.
          </li>
          <li>
            <strong>Provenance and fallback:</strong> every report records the requested
            provider, actual provider, model, and fallback reason. A provider failure falls
            back to deterministic analysis and is labelled as such — never presented as a
            live model result. Model findings with quoted evidence that cannot be found in
            the document are discarded, and severe deterministic findings are always kept.
          </li>
          <li>
            <strong>Versioned guidance (RAG):</strong> twelve short Samanta guidance entries
            are stored in the database with keys and versions. They are retrieved by barrier
            category and cited in reports. They are not an official legal or WCAG standard.
          </li>
          <li>
            <strong>Explainable scoring:</strong> the numeric score is calculated in Python
            from structured findings and coverage, never invented by a model. Self-reported
            model confidence is not requested and does not affect deductions.
          </li>
          <li>
            <strong>Improvement assistant:</strong> for one finding at a time, a transparent
            rule-based rewrite is offered for the relevant excerpt, with a check that
            detected facts (dates, numbers, contacts, amounts) are preserved. Suggestions
            require human review and never modify the original document automatically.
          </li>
        </ul>
        <p className="mt-3 text-sm text-slate-600">
          English-only analysis: documents that are not predominantly English/Latin script
          are marked not assessed rather than scored misleadingly.
        </p>
      </section>

      <section className="mb-8">
        <h2 className="mb-2 text-xl font-bold text-slate-900">Privacy and retention</h2>
        <p className="text-sm leading-relaxed text-slate-700">
          Reports are anonymous; there are no user accounts and no public report listing. A
          one-time high-entropy access key is returned when a report is created; only its
          SHA-256 hash is stored by the server. The browser keeps the key in local storage so
          the report page survives a refresh, and reports expire after 24 hours by default.
          You can delete a report explicitly from its report page or saved reports list.
        </p>
      </section>

      <section className="mb-8">
        <h2 className="mb-2 text-xl font-bold text-slate-900">SDG alignment</h2>
        <div className="mb-3 flex flex-wrap gap-2">
          <SDGBadge compact />
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#c5192d] px-3 py-1 text-xs font-semibold text-white">
            SDG 4 · Quality Education
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#00689d] px-3 py-1 text-xs font-semibold text-white">
            SDG 16 · Peace, Justice &amp; Strong Institutions
          </span>
        </div>
        <p className="text-sm leading-relaxed text-slate-700">
          The primary focus is SDG 10 (Reduced Inequalities) — helping organizations remove
          barriers that create unequal access to public services. It also supports SDG 4 by
          making educational opportunities like scholarships easier to understand, and SDG
          16 by supporting more transparent, accessible public institutions.
        </p>
      </section>

      <section className="mb-8">
        <h2 className="mb-2 text-xl font-bold text-slate-900">Limitations</h2>
        <p className="text-sm leading-relaxed text-slate-700">
          Samanta AI cannot perfectly determine whether a document is accessible to every
          person. Its twelve checks are heuristics, automated readability formulas were
          designed for English, and AI-generated findings are suggestions, not guarantees.
          This platform does not replace accessibility experts, legal review, or usability
          testing with real users — see the Responsible AI page for more.
        </p>
      </section>
    </div>
  );
}
