import { Link } from "react-router-dom";
import SDGBadge from "../components/SDGBadge";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

const barrierTypes = [
  { title: "Language", desc: "Is it only in one language? Are important terms hard to understand?" },
  { title: "Readability", desc: "Long sentences and difficult words make text hard to follow." },
  { title: "Instructions", desc: "Are the steps, documents, and deadline clearly explained?" },
  { title: "Document Design", desc: "Missing headings or huge blocks of text are hard to scan." },
  { title: "Digital Access", desc: "Is there a way to get help if someone can't use a website?" },
  { title: "Missing Info", desc: "Are contact details, eligibility, or steps left out?" },
];

const workflow = [
  {
    title: "12 registered checks",
    desc: "Readability, structure, instruction clarity, digital access, and completeness checks run deterministically and record what was actually assessed.",
  },
  {
    title: "Coverage before score",
    desc: "Coverage is reported separately. Below 70% coverage the report says “Limited assessment” and issues no numeric score.",
  },
  {
    title: "Visible AI provenance",
    desc: "Groq is the primary AI provider, with deterministic checks always retained. Every report shows the provider actually used, the model, and any fallback reason.",
  },
  {
    title: "Human-reviewed improvements",
    desc: "Excerpt suggestions check that dates, numbers, contacts, and amounts are preserved, and always require a person to review and accept them.",
  },
];

export default function Home() {
  useDocumentTitle("Inclusion & Accessibility Gap Auditor");
  return (
    <div>
      <section className="bg-gradient-to-b from-brand-50 to-white">
        <div className="mx-auto max-w-5xl px-4 py-16 text-center sm:px-6 sm:py-20">
          <div className="mb-6 flex justify-center">
            <SDGBadge />
          </div>
          <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl">
            Samanta AI
          </h1>
          <p className="mt-3 text-lg font-medium text-brand-800 sm:text-xl">
            AI-Powered Inclusion &amp; Accessibility Gap Auditor
          </p>
          <p className="mx-auto mt-6 max-w-2xl text-base text-slate-700 sm:text-lg">
            Many government notices, scholarship forms, and public documents are written in
            complicated language, with unclear steps and poor structure. This can make it
            hard for students, elderly people, or people who prefer regional languages to
            actually use the service — even if they qualify for it.
          </p>
          <p className="mx-auto mt-4 max-w-2xl text-base font-semibold text-slate-800 sm:text-lg">
            Samanta AI reads a document and finds the barriers in it — not in the person
            reading it.
          </p>
          <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
            <Link
              to="/analyze"
              className="inline-flex items-center justify-center rounded-xl bg-brand-600 px-6 py-3 font-semibold text-white shadow-sm transition-colors hover:bg-brand-700"
            >
              Analyze a Document
            </Link>
            <Link
              to="/about"
              className="inline-flex items-center justify-center rounded-xl border border-brand-300 bg-white px-6 py-3 font-semibold text-brand-800 transition-colors hover:bg-brand-50"
            >
              Learn how it works
            </Link>
          </div>
          <p className="mt-4 text-xs text-slate-600">
            Anonymous reports · access link saved in this browser · default 24-hour retention
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-5xl px-4 py-14 sm:px-6">
        <div className="mb-10 text-center">
          <h2 className="text-2xl font-bold text-slate-900">The core idea</h2>
          <p className="mx-auto mt-2 max-w-2xl text-slate-700">
            &ldquo;Do not judge people. Identify barriers in the system.&rdquo; Samanta AI
            checks a document across six categories that commonly create accessibility
            barriers.
          </p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {barrierTypes.map((b) => (
            <div key={b.title} className="rounded-xl border border-slate-200 bg-white p-5">
              <h3 className="mb-1 font-semibold text-slate-900">{b.title}</h3>
              <p className="text-sm text-slate-700">{b.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-white py-14">
        <div className="mx-auto max-w-5xl px-4 sm:px-6">
          <div className="mb-8 text-center">
            <h2 className="text-2xl font-bold text-slate-900">What makes the audit honest</h2>
            <p className="mx-auto mt-2 max-w-2xl text-slate-700">
              Samanta AI is an accessibility screening aid grounded in versioned Samanta
              guidance. It is not a legal or WCAG certification.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {workflow.map((item) => (
              <div key={item.title} className="rounded-xl border border-slate-200 bg-slate-50 p-5">
                <h3 className="mb-1 font-semibold text-slate-900">{item.title}</h3>
                <p className="text-sm text-slate-700">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="bg-slate-900">
        <div className="mx-auto max-w-5xl px-4 py-14 text-center sm:px-6">
          <h2 className="text-2xl font-bold text-white">See it in action</h2>
          <p className="mx-auto mt-2 max-w-xl text-slate-200">
            Upload a PDF notice or paste some text. Samanta AI will check it, explain what
            it found, show its coverage and provenance, and suggest fact-checked revisions.
          </p>
          <Link
            to="/analyze"
            className="mt-6 inline-flex items-center justify-center rounded-xl bg-white px-6 py-3 font-semibold text-slate-900 transition-colors hover:bg-slate-100"
          >
            Try it now
          </Link>
        </div>
      </section>
    </div>
  );
}
