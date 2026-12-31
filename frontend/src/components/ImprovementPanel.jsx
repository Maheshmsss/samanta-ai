import { useId, useState } from "react";
import { improveAnalysis } from "../api/client";

export default function ImprovementPanel({ analysisId, token, findingId }) {
  const [state, setState] = useState({ status: "idle", data: null, error: "" });
  const [copyStatus, setCopyStatus] = useState("");
  const panelId = useId();
  const headingId = useId();

  const loading = state.status === "loading";
  const suggestion = state.data;

  async function handleRequest() {
    if (loading) return;
    setCopyStatus("");
    setState({ status: "loading", data: null, error: "" });
    try {
      const data = await improveAnalysis(analysisId, token, findingId);
      setState({ status: "success", data, error: "" });
    } catch (err) {
      setState({
        status: "error",
        data: null,
        error:
          err && err.message
            ? err.message
            : "We couldn't prepare a suggestion. Please try again.",
      });
    }
  }

  async function handleCopy() {
    if (!suggestion) return;
    try {
      if (!navigator.clipboard || !navigator.clipboard.writeText) {
        throw new Error("clipboard unavailable");
      }
      await navigator.clipboard.writeText(suggestion.improved_text);
      setCopyStatus("Copied the suggested text to the clipboard.");
    } catch {
      setCopyStatus(
        "Could not copy automatically. Select the suggested text and copy it manually.",
      );
    }
  }

  return (
    <div className="mt-4 border-t border-slate-100 pt-4 print:hidden">
      <button
        type="button"
        onClick={handleRequest}
        disabled={loading}
        aria-expanded={Boolean(suggestion)}
        aria-controls={panelId}
        className="inline-flex items-center justify-center rounded-lg border border-brand-300 bg-white px-4 py-2 text-sm font-semibold text-brand-800 hover:bg-brand-50 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {loading
          ? "Preparing suggestion…"
          : suggestion
            ? "Request another suggestion"
            : "Suggest improvement"}
      </button>
      <p className="mt-1.5 text-xs text-slate-600">
        Creates a rule-based rewrite of the relevant excerpt with a fact-preservation
        check. The original document and report are never modified.
      </p>

      <div id={panelId} className="mt-3" aria-live="polite">
        {state.status === "error" && (
          <p
            role="alert"
            className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800"
          >
            {state.error}
          </p>
        )}

        {suggestion && (
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <h4 id={headingId} className="text-sm font-bold text-slate-900">
              Suggested revision — human review required
            </h4>

            <div className="mt-3 grid gap-3 lg:grid-cols-2">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Original excerpt
                </p>
                <pre className="mt-1 whitespace-pre-wrap break-words rounded-lg border border-slate-200 bg-white p-3 font-sans text-sm text-slate-800">
                  {suggestion.original_text}
                </pre>
              </div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">
                  Suggested revision
                </p>
                <pre className="mt-1 whitespace-pre-wrap break-words rounded-lg border border-brand-200 bg-white p-3 font-sans text-sm text-slate-900">
                  {suggestion.improved_text}
                </pre>
              </div>
            </div>

            <p
              className={`mt-3 rounded-lg px-3 py-2 text-sm ${
                suggestion.fact_preservation_verified
                  ? "bg-emerald-50 text-emerald-900"
                  : "bg-amber-50 text-amber-900"
              }`}
            >
              <strong>
                {suggestion.fact_preservation_verified
                  ? "Fact-preservation check passed."
                  : "Fact-preservation check could not be verified."}
              </strong>{" "}
              {suggestion.requires_human_review
                ? "Human review is required before use. "
                : ""}
              {suggestion.message}
            </p>

            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              <div>
                <h5 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  What changed
                </h5>
                <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-slate-700">
                  {(suggestion.changes || []).map((change, index) => (
                    <li key={index}>{change}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h5 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Facts detected and checked
                </h5>
                {(suggestion.preserved_facts || []).length > 0 ? (
                  <ul className="mt-1 flex flex-wrap gap-1.5">
                    {suggestion.preserved_facts.map((fact, index) => (
                      <li
                        key={index}
                        className="rounded-full bg-white px-2.5 py-0.5 text-xs text-slate-700 ring-1 ring-slate-300"
                      >
                        {fact}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-1 text-sm text-slate-600">
                    No dates, numbers, contact details, or amounts were detected in this
                    excerpt.
                  </p>
                )}
              </div>
            </div>

            <div className="mt-4 flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={handleCopy}
                className="rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-900"
              >
                Copy suggested text
              </button>
              <p role="status" className="text-xs text-slate-600">
                {copyStatus}
              </p>
            </div>
            <p className="mt-2 text-xs text-slate-600">
              This suggestion is not applied automatically. Only a person can decide whether
              to update the original document, and the exported report is unchanged until you
              accept changes in your own source document.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
