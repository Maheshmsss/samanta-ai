import SDGBadge from "../components/SDGBadge";

export default function About() {
  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-12">
      <h1 className="text-3xl font-bold text-slate-900 mb-2">About Samanta AI</h1>
      <p className="text-slate-600 mb-8">
        An India-focused, multilingual-aware, explainable AI accessibility audit prototype
        for public and community services.
      </p>

      <section className="mb-8">
        <h2 className="text-xl font-bold text-slate-900 mb-2">The Problem</h2>
        <p className="text-slate-600 text-sm leading-relaxed">
          Public notices — scholarship announcements, health advisories, admission notices —
          are often written in complicated, formal language with unclear instructions and
          poor structure. A student may technically be eligible for a scholarship but still
          struggle to understand the notice or complete the application. This especially
          affects people with limited literacy, people who prefer regional languages, elderly
          users, people with disabilities, and people with limited digital access.
        </p>
      </section>

      <section className="mb-8">
        <h2 className="text-xl font-bold text-slate-900 mb-2">The Solution</h2>
        <p className="text-slate-600 text-sm leading-relaxed">
          Samanta AI analyzes a public-service document and identifies barriers across six
          categories: language accessibility, readability, instruction clarity, visual/document
          accessibility, digital accessibility, and information completeness. It produces an
          explainable accessibility score, evidence-based findings, and plain-language
          suggestions — so organizations can improve their own materials.
        </p>
      </section>

      <section className="mb-8">
        <h2 className="text-xl font-bold text-slate-900 mb-2">AI Used</h2>
        <ul className="text-slate-600 text-sm leading-relaxed list-disc list-inside space-y-1">
          <li>Deterministic NLP: readability formulas (Flesch Reading Ease/Kincaid) and document-structure heuristics.</li>
          <li>LLM analysis (optional): a configurable, OpenAI-compatible model producing structured JSON findings.</li>
          <li>Lightweight RAG: a local knowledge base of accessibility/plain-language guidance, retrieved by barrier category and used to ground recommendations.</li>
          <li>Explainable scoring: the numeric score is always calculated in Python from structured findings, never invented by the AI.</li>
        </ul>
        <p className="text-sm text-slate-500 mt-3">
          The system runs in a free <strong>DEMO MODE</strong> using only deterministic checks when
          no AI provider key is configured, so the full workflow can always be demonstrated.
        </p>
      </section>

      <section className="mb-8">
        <h2 className="text-xl font-bold text-slate-900 mb-2">SDG Alignment</h2>
        <div className="flex flex-wrap gap-2 mb-3">
          <SDGBadge compact />
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#c5192d] text-white text-xs font-semibold px-3 py-1">
            SDG 4 · Quality Education
          </span>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#00689d] text-white text-xs font-semibold px-3 py-1">
            SDG 16 · Peace, Justice & Strong Institutions
          </span>
        </div>
        <p className="text-slate-600 text-sm leading-relaxed">
          The primary focus is SDG 10 (Reduced Inequalities) — helping organizations remove
          barriers that create unequal access to public services. It also supports SDG 4 by
          making educational opportunities like scholarships easier to understand, and SDG 16
          by supporting more transparent, accessible public institutions.
        </p>
      </section>

      <section className="mb-8">
        <h2 className="text-xl font-bold text-slate-900 mb-2">Limitations</h2>
        <p className="text-slate-600 text-sm leading-relaxed">
          Samanta AI cannot perfectly determine whether a document is accessible to every
          person. Automated checks can miss context-specific issues, and AI-generated
          findings are recommendations, not guarantees. This system does not replace human
          accessibility experts or usability testing with real users — see the Responsible AI
          page for more.
        </p>
      </section>
    </div>
  );
}
