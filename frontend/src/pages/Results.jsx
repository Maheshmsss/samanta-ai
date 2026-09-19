import { Link, Navigate } from "react-router-dom";
import { useAnalysis } from "../context/AnalysisContext";
import ScoreGauge from "../components/ScoreGauge";
import BarrierCard from "../components/BarrierCard";
import SeverityBadge from "../components/SeverityBadge";
import { formatCategory } from "../utils/format";

export default function Results() {
  const { analysis } = useAnalysis();

  if (!analysis) {
    return <Navigate to="/analyze" replace />;
  }

  const {
    score,
    score_label,
    barriers,
    overall_reasoning,
    missing_information,
    simplification_suggestions,
    ai_mode,
    confidence,
  } = analysis;

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
        <h1 className="text-3xl font-bold text-slate-900">Accessibility Results</h1>
        {ai_mode === "mock" && (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-800 text-white text-xs font-semibold px-3 py-1">
            DEMO MODE — offline analysis
          </span>
        )}
      </div>
      <p className="text-slate-600 mb-8">
        This assessment looks at the document, not the people who read it.
      </p>

      <div className="grid sm:grid-cols-[220px_1fr] gap-6 mb-10 items-start">
        <ScoreGauge score={score} label={score_label} />
        <div className="rounded-2xl border border-slate-200 bg-white p-6">
          <h2 className="font-semibold text-slate-900 mb-2">Why this score?</h2>
          <p className="text-sm text-slate-600 leading-relaxed">{overall_reasoning}</p>
          {typeof confidence === "number" && (
            <p className="mt-3 text-xs text-slate-400">
              AI confidence in this assessment: {Math.round(confidence * 100)}%. Recommendations
              should be reviewed by a human before being applied.
            </p>
          )}
        </div>
      </div>

      <section className="mb-10">
        <h2 className="text-xl font-bold text-slate-900 mb-4">Barrier Summary</h2>
        {barriers.length === 0 ? (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-5 py-4 text-emerald-800">
            No major accessibility barriers were detected by our checks. Nice work! Consider a
            manual review for anything automated checks might miss.
          </div>
        ) : (
          <div className="grid sm:grid-cols-2 gap-2 mb-6">
            {barriers.map((b, i) => (
              <div
                key={i}
                className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-4 py-2.5"
              >
                <span className="text-sm font-medium text-slate-700">{formatCategory(b.category)}</span>
                <SeverityBadge severity={b.severity} />
              </div>
            ))}
          </div>
        )}

        <div className="grid gap-4">
          {barriers.map((b, i) => (
            <BarrierCard key={i} barrier={b} />
          ))}
        </div>
      </section>

      {missing_information?.length > 0 && (
        <section className="mb-10">
          <h2 className="text-xl font-bold text-slate-900 mb-4">Missing Information</h2>
          <ul className="grid gap-2">
            {missing_information.map((item, i) => (
              <li
                key={i}
                className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800"
              >
                <span aria-hidden="true">⚠️</span>
                {item}
              </li>
            ))}
          </ul>
        </section>
      )}

      {simplification_suggestions?.length > 0 && (
        <section className="mb-10">
          <h2 className="text-xl font-bold text-slate-900 mb-4">Simplified Language Suggestions</h2>
          <div className="grid gap-4">
            {simplification_suggestions.map((s, i) => (
              <div key={i} className="rounded-xl border border-slate-200 bg-white p-5">
                <p className="text-xs font-semibold text-slate-400 mb-1">ORIGINAL</p>
                <p className="text-sm text-slate-700 mb-3">{s.original}</p>
                <p className="text-xs font-semibold text-brand-600 mb-1">SUGGESTED</p>
                <p className="text-sm text-brand-900 font-medium">{s.simplified}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      <div className="flex flex-col sm:flex-row gap-3">
        <Link
          to="/report"
          className="inline-flex items-center justify-center rounded-xl bg-brand-600 px-6 py-3 text-white font-semibold shadow-sm hover:bg-brand-700 transition-colors"
        >
          View Full Report
        </Link>
        <Link
          to="/analyze"
          className="inline-flex items-center justify-center rounded-xl bg-white px-6 py-3 text-brand-700 font-semibold border border-brand-200 hover:bg-brand-50 transition-colors"
        >
          Analyze another document
        </Link>
      </div>
    </div>
  );
}
