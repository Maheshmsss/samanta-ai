import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError, deleteAnalysis, getAnalysis } from "../api/client";
import { useAnalysis } from "../hooks/useAnalysis";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import {
  getHistoryEntry,
  removeHistoryEntry,
  updateHistoryMetadata,
} from "../utils/reportStore";
import {
  downloadReportHtml,
  downloadReportJson,
  printReport,
} from "../utils/exportReport";
import { formatDate } from "../utils/format";
import ScoreGauge from "../components/ScoreGauge";
import CoveragePanel from "../components/CoveragePanel";
import ProvenancePanel from "../components/ProvenancePanel";
import BarrierCard from "../components/BarrierCard";

const ACTION_BUTTON =
  "inline-flex items-center justify-center rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60";

const UNAVAILABLE_MESSAGE =
  "This report isn't available in this browser. Reports are anonymous, and access needs the link saved when the report was created on this device. Access keys are never shown again after creation.";

export default function Report() {
  const { analysisId } = useParams();
  // Keying by analysis id gives each report a fresh local state tree, so
  // navigating between reports never needs synchronous state resets in effects.
  return <ReportView key={analysisId} analysisId={analysisId} />;
}

function ReportView({ analysisId }) {
  const navigate = useNavigate();
  const { analysis: contextAnalysis, setAnalysis } = useAnalysis();

  const initialEntry = getHistoryEntry(analysisId);
  const initialCached =
    contextAnalysis && contextAnalysis.analysis_id === analysisId
      ? contextAnalysis
      : null;
  const initialToken =
    initialCached?.capability_token || initialEntry?.capability_token || null;

  const [report, setReport] = useState(initialCached);
  const [status, setStatus] = useState(
    initialCached ? "ready" : initialToken ? "loading" : "unavailable",
  );
  const [errorMessage, setErrorMessage] = useState(
    initialToken ? "" : UNAVAILABLE_MESSAGE,
  );
  const [hasStoredEntry, setHasStoredEntry] = useState(Boolean(initialEntry));
  const [forgotten, setForgotten] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState("");
  const headingRef = useRef(null);

  useDocumentTitle(report ? "Accessibility report" : "Report");

  useEffect(() => {
    if (!initialToken || initialCached) return undefined;
    let cancelled = false;

    getAnalysis(analysisId, initialToken)
      .then((data) => {
        if (cancelled) return;
        setReport(data);
        setStatus("ready");
        updateHistoryMetadata(data);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 404) {
          setStatus("unavailable");
          setErrorMessage(
            "This report was not found, has expired, or the access key saved in this browser is no longer valid.",
          );
        } else {
          setStatus("error");
          setErrorMessage(
            (err && err.message) ||
              "We couldn't load this report. Please check your connection and try again.",
          );
        }
      });

    return () => {
      cancelled = true;
    };
  }, [analysisId, initialToken, initialCached]);

  useEffect(() => {
    if (status === "ready" && report && headingRef.current) {
      headingRef.current.focus();
    }
  }, [status, report]);

  const token =
    report?.capability_token ||
    (contextAnalysis && contextAnalysis.analysis_id === analysisId
      ? contextAnalysis.capability_token
      : null) ||
    getHistoryEntry(analysisId)?.capability_token ||
    null;

  async function handleDelete() {
    if (!token) {
      setDeleteError(
        "The access key for this report isn't available in this browser, so it can't be deleted here.",
      );
      return;
    }
    setDeleting(true);
    setDeleteError("");
    try {
      await deleteAnalysis(analysisId, token);
      removeHistoryEntry(analysisId);
      setAnalysis(null);
      navigate("/analyze", {
        replace: true,
        state: { notice: "Report deleted from the server and from this browser." },
      });
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        removeHistoryEntry(analysisId);
        setAnalysis(null);
        navigate("/analyze", {
          replace: true,
          state: {
            notice:
              "This report was already deleted or had expired, so it was removed from this browser.",
          },
        });
        return;
      }
      setDeleting(false);
      setDeleteError(
        (err && err.message) ||
          "We couldn't delete this report. Please try again.",
      );
    }
  }

  function handleForget() {
    removeHistoryEntry(analysisId);
    setHasStoredEntry(false);
    setForgotten(true);
  }

  if (status === "loading") {
    return (
      <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6" role="status" aria-live="polite">
        <h1 className="text-2xl font-bold text-slate-900">Loading report…</h1>
        <p className="mt-2 text-slate-700">Fetching the saved accessibility report.</p>
      </div>
    );
  }

  if (status !== "ready" || !report) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 sm:px-6">
        <h1 className="text-3xl font-bold text-slate-900">
          {status === "unavailable" ? "Report not available" : "Couldn't load this report"}
        </h1>
        <p role="alert" className="mt-3 text-slate-700">
          {errorMessage}
        </p>
        {forgotten && (
          <p role="status" className="mt-3 rounded-lg bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
            This report link was removed from this browser&apos;s saved reports.
          </p>
        )}
        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            to="/analyze"
            className="inline-flex items-center justify-center rounded-xl bg-brand-600 px-5 py-2.5 font-semibold text-white hover:bg-brand-700"
          >
            Analyze a document
          </Link>
          <Link
            to="/history"
            className="inline-flex items-center justify-center rounded-xl border border-slate-300 bg-white px-5 py-2.5 font-semibold text-slate-800 hover:bg-slate-50"
          >
            Saved reports
          </Link>
          {hasStoredEntry && (
            <button type="button" onClick={handleForget} className={ACTION_BUTTON}>
              Remove from this browser
            </button>
          )}
          {status === "error" && (
            <button
              type="button"
              onClick={() => window.location.reload()}
              className={ACTION_BUTTON}
            >
              Try again
            </button>
          )}
        </div>
      </div>
    );
  }

  const barriers = Array.isArray(report.barriers) ? report.barriers : [];
  const missingInformation = Array.isArray(report.missing_information)
    ? report.missing_information
    : [];
  const suggestions = Array.isArray(report.simplification_suggestions)
    ? report.simplification_suggestions
    : [];

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 print:max-w-none print:px-0 print:py-0">
      <div className="no-print mb-5 flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/history"
          className="rounded-lg text-sm font-semibold text-brand-800 underline hover:text-brand-900"
        >
          ← Back to saved reports
        </Link>
        <div role="group" aria-label="Report actions" className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => downloadReportHtml(report)}
            className={ACTION_BUTTON}
          >
            Export HTML
          </button>
          <button
            type="button"
            onClick={() => downloadReportJson(report)}
            className={ACTION_BUTTON}
          >
            Export JSON
          </button>
          <button type="button" onClick={() => printReport()} className={ACTION_BUTTON}>
            Print
          </button>
          <button
            type="button"
            onClick={() => {
              setConfirmDelete(true);
              setDeleteError("");
            }}
            className="inline-flex items-center justify-center rounded-lg border border-rose-300 bg-white px-3 py-2 text-sm font-semibold text-rose-800 hover:bg-rose-50"
          >
            Delete report
          </button>
        </div>
      </div>

      {confirmDelete && (
        <div
          role="alertdialog"
          aria-labelledby="delete-dialog-title"
          aria-describedby="delete-dialog-description"
          className="no-print mb-5 rounded-xl border border-rose-300 bg-rose-50 p-4"
        >
          <h2 id="delete-dialog-title" className="text-base font-bold text-rose-900">
            Delete this report?
          </h2>
          <p id="delete-dialog-description" className="mt-1 text-sm text-rose-900">
            This permanently removes the report and its extracted text from the server and
            removes its access key from this browser. It cannot be undone.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleDelete}
              disabled={deleting}
              className="rounded-lg bg-rose-700 px-3 py-2 text-sm font-semibold text-white hover:bg-rose-800 disabled:opacity-60"
            >
              {deleting ? "Deleting…" : "Yes, delete report"}
            </button>
            <button
              type="button"
              onClick={() => setConfirmDelete(false)}
              disabled={deleting}
              className={ACTION_BUTTON}
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {deleteError && (
        <p
          role="alert"
          className="no-print mb-5 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
        >
          {deleteError}
        </p>
      )}

      <article className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8 print:border-none print:p-0 print:shadow-none">
        <header className="border-b border-slate-200 pb-4">
          <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">
            Samanta AI
          </p>
          <h1
            ref={headingRef}
            tabIndex={-1}
            className="text-2xl font-bold text-slate-900 outline-none"
          >
            Accessibility Audit Report
          </h1>
          <p className="mt-1 text-sm text-slate-700">
            {report.filename
              ? `Document: ${report.filename}`
              : "Pasted text analysis"}{" "}
            · Generated {formatDate(report.created_at)}
          </p>
        </header>

        <section
          aria-labelledby="score-heading"
          className="mt-6 grid items-start gap-6 sm:grid-cols-[220px_1fr]"
        >
          <ScoreGauge
            score={report.score}
            label={report.score_label}
            coveragePercent={report.coverage_percent}
            coverageStatus={report.coverage_status}
          />
          <div>
            <h2 id="score-heading" className="text-lg font-bold text-slate-900">
              Why this score?
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-700">
              {report.overall_reasoning || "No reasoning was recorded for this report."}
            </p>
            {report.summary && (
              <div className="mt-4">
                <h3 className="text-sm font-semibold text-slate-900">Document summary</h3>
                <p className="mt-1 text-sm text-slate-700">{report.summary}</p>
              </div>
            )}
          </div>
        </section>

        <div className="mt-8 grid gap-5">
          <ProvenancePanel report={report} />
          <CoveragePanel
            coveragePercent={report.coverage_percent}
            assessedChecks={report.assessed_checks}
            totalChecks={report.total_checks}
            coverageStatus={report.coverage_status}
            checks={report.checks}
          />
        </div>

        <section aria-labelledby="barriers-heading" className="mt-8">
          <h2 id="barriers-heading" className="text-lg font-bold text-slate-900">
            Barriers found ({barriers.length})
          </h2>
          {barriers.length === 0 ? (
            <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50 px-5 py-4 text-sm text-emerald-900">
              No barriers were flagged by the assessed checks. Consider a manual review for
              issues automated checks might miss.
            </div>
          ) : (
            <div className="mt-3 grid gap-4">
              {barriers.map((barrier, index) => (
                <BarrierCard
                  key={barrier.finding_id || `${barrier.check_id || "finding"}-${index}`}
                  barrier={barrier}
                  analysisId={report.analysis_id}
                  token={token}
                />
              ))}
            </div>
          )}
        </section>

        {missingInformation.length > 0 && (
          <section aria-labelledby="missing-heading" className="mt-8">
            <h2 id="missing-heading" className="text-lg font-bold text-slate-900">
              Missing information
            </h2>
            <ul className="mt-3 grid gap-2">
              {missingInformation.map((item, index) => (
                <li
                  key={index}
                  className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900"
                >
                  <span aria-hidden="true">⚠</span>
                  {item}
                </li>
              ))}
            </ul>
          </section>
        )}

        {suggestions.length > 0 && (
          <section aria-labelledby="suggestions-heading" className="mt-8">
            <h2 id="suggestions-heading" className="text-lg font-bold text-slate-900">
              Simplified language suggestions
            </h2>
            <div className="mt-3 grid gap-3">
              {suggestions.map((suggestion, index) => (
                <div
                  key={index}
                  className="rounded-xl border border-slate-200 bg-white p-4 print:break-inside-avoid"
                >
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                    Original
                  </p>
                  <p className="mb-3 text-sm text-slate-800">{suggestion.original}</p>
                  <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">
                    Suggested
                  </p>
                  <p className="text-sm font-medium text-brand-900">{suggestion.simplified}</p>
                </div>
              ))}
            </div>
          </section>
        )}

        <section aria-labelledby="preview-heading" className="mt-8">
          <h2 id="preview-heading" className="text-lg font-bold text-slate-900">
            Document text (preview)
          </h2>
          <pre className="mt-2 whitespace-pre-wrap break-words rounded-lg border border-slate-200 bg-slate-50 p-3 font-sans text-xs text-slate-800 print:break-inside-avoid">
            {report.extracted_text_preview || "No preview was recorded."}
          </pre>
        </section>

        <footer className="mt-8 border-t border-slate-200 pt-4 text-xs text-slate-700">
          <p>
            This report is generated by an AI-assisted accessibility screening tool and
            should be reviewed by a human before any changes are made to an official
            service. Samanta guidance is not a legal or WCAG compliance certification.
          </p>
          <p className="mt-1">
            Reports are anonymous and expire automatically. Report access key is stored only
            in this browser. Deleting the report removes it from the server immediately.
          </p>
        </footer>
      </article>
    </div>
  );
}
