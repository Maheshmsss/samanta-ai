import { Navigate } from "react-router-dom";
import { useAnalysis } from "../context/AnalysisContext";
import { formatCategory, formatDate } from "../utils/format";

export default function Report() {
  const { analysis } = useAnalysis();

  if (!analysis) {
    return <Navigate to="/analyze" replace />;
  }

  const {
    analysis_id,
    filename,
    input_type,
    score,
    score_label,
    summary,
    overall_reasoning,
    confidence,
    ai_mode,
    barriers,
    missing_information,
    simplification_suggestions,
    extracted_text_preview,
    created_at,
  } = analysis;

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-12 print:py-4">
      <div className="flex items-center justify-between mb-6 print:hidden">
        <h1 className="text-2xl font-bold text-slate-900">Accessibility Audit Report</h1>
        <button
          onClick={() => window.print()}
          className="rounded-lg bg-slate-800 text-white px-4 py-2 text-sm font-semibold hover:bg-slate-900"
        >
          Download / Print
        </button>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-8 print:border-none print:p-0">
        <header className="border-b border-slate-100 pb-4 mb-6">
          <p className="text-xs uppercase tracking-wide text-brand-600 font-semibold">Samanta AI</p>
          <h2 className="text-xl font-bold text-slate-900">Accessibility Gap Audit Report</h2>
          <dl className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs text-slate-500">
            <div>
              <dt className="font-medium text-slate-400">Analysis ID</dt>
              <dd className="truncate">{analysis_id}</dd>
            </div>
            <div>
              <dt className="font-medium text-slate-400">Input type</dt>
              <dd className="capitalize">{input_type}{filename ? ` (${filename})` : ""}</dd>
            </div>
            <div>
              <dt className="font-medium text-slate-400">Generated</dt>
              <dd>{formatDate(created_at)}</dd>
            </div>
            <div>
              <dt className="font-medium text-slate-400">Mode</dt>
              <dd>{ai_mode === "mock" ? "Demo (offline)" : "Live AI"}</dd>
            </div>
          </dl>
        </header>

        <section className="mb-6">
          <h3 className="font-semibold text-slate-900 mb-2">Document Summary</h3>
          <p className="text-sm text-slate-600">{summary}</p>
        </section>

        <section className="mb-6">
          <h3 className="font-semibold text-slate-900 mb-2">Accessibility Score</h3>
          <p className="text-3xl font-extrabold text-slate-900">{score}<span className="text-base font-medium text-slate-400"> / 100</span></p>
          <p className="text-sm font-medium text-brand-700">{score_label}</p>
          {typeof confidence === "number" && (
            <p className="mt-1 text-xs text-slate-400">AI confidence: {Math.round(confidence * 100)}%</p>
          )}
        </section>

        <section className="mb-6">
          <h3 className="font-semibold text-slate-900 mb-2">Why This Score</h3>
          <p className="text-sm text-slate-600">{overall_reasoning}</p>
        </section>

        <section className="mb-6">
          <h3 className="font-semibold text-slate-900 mb-2">Barriers Found ({barriers.length})</h3>
          <div className="space-y-3">
            {barriers.map((b, i) => (
              <div key={i} className="border border-slate-100 rounded-lg p-3">
                <p className="text-sm font-semibold text-slate-800">
                  {formatCategory(b.category)} — <span className="capitalize">{b.severity}</span> severity
                </p>
                <p className="text-sm text-slate-600 mt-1">{b.description}</p>
                {b.evidence && <p className="text-xs text-slate-400 mt-1">Evidence: {b.evidence}</p>}
                {b.recommendation && (
                  <p className="text-xs text-brand-700 mt-1 font-medium">Recommendation: {b.recommendation}</p>
                )}
              </div>
            ))}
            {barriers.length === 0 && (
              <p className="text-sm text-slate-500">No major barriers were detected by our checks.</p>
            )}
          </div>
        </section>

        {missing_information?.length > 0 && (
          <section className="mb-6">
            <h3 className="font-semibold text-slate-900 mb-2">Missing Information</h3>
            <ul className="list-disc list-inside text-sm text-slate-600 space-y-1">
              {missing_information.map((item, i) => <li key={i}>{item}</li>)}
            </ul>
          </section>
        )}

        {simplification_suggestions?.length > 0 && (
          <section className="mb-6">
            <h3 className="font-semibold text-slate-900 mb-2">Simplified Language Suggestions</h3>
            <div className="space-y-3">
              {simplification_suggestions.map((s, i) => (
                <div key={i} className="text-sm">
                  <p className="text-slate-500">Original: <span className="text-slate-700">{s.original}</span></p>
                  <p className="text-brand-700 font-medium">Suggested: {s.simplified}</p>
                </div>
              ))}
            </div>
          </section>
        )}

        <section className="mb-2">
          <h3 className="font-semibold text-slate-900 mb-2">Document Text (preview)</h3>
          <p className="text-xs text-slate-500 whitespace-pre-wrap bg-slate-50 rounded-lg p-3">
            {extracted_text_preview}
          </p>
        </section>

        <footer className="mt-8 pt-4 border-t border-slate-100 text-xs text-slate-400">
          This report is generated by an AI-assisted prototype and should be reviewed by a
          human before any changes are made to an official service. See the Responsible AI
          page for details on limitations.
        </footer>
      </div>
    </div>
  );
}
