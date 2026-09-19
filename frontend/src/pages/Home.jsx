import { Link } from "react-router-dom";
import SDGBadge from "../components/SDGBadge";

const barrierTypes = [
  { title: "Language", desc: "Is it only in one language? Are important terms hard to understand?" },
  { title: "Readability", desc: "Long sentences and difficult words make text hard to follow." },
  { title: "Instructions", desc: "Are the steps, documents, and deadline clearly explained?" },
  { title: "Document Design", desc: "Missing headings or huge blocks of text are hard to scan." },
  { title: "Digital Access", desc: "Is there a way to get help if someone can't use a website?" },
  { title: "Missing Info", desc: "Are contact details, eligibility, or steps left out?" },
];

export default function Home() {
  return (
    <div>
      <section className="bg-gradient-to-b from-brand-50 to-white">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 py-16 sm:py-20 text-center">
          <div className="flex justify-center mb-6">
            <SDGBadge />
          </div>
          <h1 className="text-4xl sm:text-5xl font-extrabold text-slate-900 tracking-tight">
            Samanta AI
          </h1>
          <p className="mt-3 text-lg sm:text-xl font-medium text-brand-700">
            AI-Powered Inclusion &amp; Accessibility Gap Auditor
          </p>
          <p className="mt-6 max-w-2xl mx-auto text-slate-600 text-base sm:text-lg">
            Many government notices, scholarship forms, and public documents are written in
            complicated language, with unclear steps and poor structure. This can make it
            hard for students, elderly people, or people who prefer regional languages to
            actually use the service — even if they qualify for it.
          </p>
          <p className="mt-4 max-w-2xl mx-auto text-slate-600 text-base sm:text-lg font-semibold">
            Samanta AI reads a document and finds the barriers in it — not in the person
            reading it.
          </p>
          <div className="mt-8 flex flex-col sm:flex-row gap-3 justify-center">
            <Link
              to="/analyze"
              className="inline-flex items-center justify-center rounded-xl bg-brand-600 px-6 py-3 text-white font-semibold shadow-sm hover:bg-brand-700 transition-colors"
            >
              Analyze a Document
            </Link>
            <Link
              to="/about"
              className="inline-flex items-center justify-center rounded-xl bg-white px-6 py-3 text-brand-700 font-semibold border border-brand-200 hover:bg-brand-50 transition-colors"
            >
              Learn how it works
            </Link>
          </div>
        </div>
      </section>

      <section className="max-w-5xl mx-auto px-4 sm:px-6 py-14">
        <div className="text-center mb-10">
          <h2 className="text-2xl font-bold text-slate-900">The core idea</h2>
          <p className="mt-2 text-slate-600 max-w-2xl mx-auto">
            "Do not judge people. Identify barriers in the system." Samanta AI checks a
            document across six categories that commonly create accessibility barriers.
          </p>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {barrierTypes.map((b) => (
            <div key={b.title} className="rounded-xl border border-slate-200 bg-white p-5">
              <h3 className="font-semibold text-slate-900 mb-1">{b.title}</h3>
              <p className="text-sm text-slate-600">{b.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-slate-900">
        <div className="max-w-5xl mx-auto px-4 sm:px-6 py-14 text-center">
          <h2 className="text-2xl font-bold text-white">See it in action</h2>
          <p className="mt-2 text-slate-300 max-w-xl mx-auto">
            Upload a PDF notice or paste some text. Samanta AI will score it, explain why,
            and suggest simpler wording — in a few seconds, and for free in demo mode.
          </p>
          <Link
            to="/analyze"
            className="mt-6 inline-flex items-center justify-center rounded-xl bg-white px-6 py-3 text-slate-900 font-semibold hover:bg-slate-100 transition-colors"
          >
            Try it now
          </Link>
        </div>
      </section>
    </div>
  );
}
