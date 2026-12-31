import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, deleteAnalysis } from "../api/client";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import {
  loadHistory,
  removeHistoryEntry,
} from "../utils/reportStore";
import { formatDate, formatPercent, formatProvider } from "../utils/format";

function displayName(entry) {
  return entry.filename || "Pasted text";
}

export default function ReportHistory() {
  useDocumentTitle("Saved reports");
  const [entries, setEntries] = useState(() => loadHistory());
  const [confirmId, setConfirmId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const refresh = useCallback(() => {
    setEntries(loadHistory());
  }, []);

  useEffect(() => {
    function handleStorage(event) {
      if (
        event.key === null ||
        String(event.key).startsWith("samanta.reportHistory")
      ) {
        refresh();
      }
    }
    window.addEventListener("storage", handleStorage);
    return () => window.removeEventListener("storage", handleStorage);
  }, [refresh]);

  async function handleDelete(entry) {
    setDeletingId(entry.analysis_id);
    setError("");
    setMessage("");
    try {
      await deleteAnalysis(entry.analysis_id, entry.capability_token);
      removeHistoryEntry(entry.analysis_id);
      refresh();
      setConfirmId(null);
      setMessage(`Deleted “${displayName(entry)}” from the server and this browser.`);
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        removeHistoryEntry(entry.analysis_id);
        refresh();
        setConfirmId(null);
        setMessage(
          `“${displayName(entry)}” was already deleted or had expired, so it was removed from this browser.`,
        );
      } else {
        setError(
          (err && err.message) ||
            "We couldn't delete this report. Please check your connection and try again.",
        );
      }
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Saved reports</h1>
          <p className="mt-2 text-slate-700">
            Reports are anonymous. Their access keys are kept only in this browser&apos;s
            local storage so you can reopen or delete them; each report expires after 24
            hours by default.
          </p>
        </div>
        <Link
          to="/analyze"
          className="inline-flex items-center justify-center rounded-xl bg-brand-600 px-5 py-2.5 font-semibold text-white hover:bg-brand-700"
        >
          Analyze a document
        </Link>
      </div>

      {message && (
        <p
          role="status"
          className="mt-6 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900"
        >
          {message}
        </p>
      )}
      {error && (
        <p
          role="alert"
          className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
        >
          {error}
        </p>
      )}

      {entries.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-8 text-center">
          <h2 className="text-lg font-semibold text-slate-900">
            No saved reports in this browser
          </h2>
          <p className="mt-2 text-sm text-slate-700">
            Reports you analyze here will appear in this list for 24 hours. Clearing browser
            storage or using another device removes access to anonymous reports.
          </p>
          <Link
            to="/analyze"
            className="mt-5 inline-flex items-center justify-center rounded-xl bg-brand-600 px-5 py-2.5 font-semibold text-white hover:bg-brand-700"
          >
            Analyze your first document
          </Link>
        </div>
      ) : (
        <ul className="mt-8 grid gap-3">
          {entries.map((entry) => {
            const name = displayName(entry);
            const isConfirming = confirmId === entry.analysis_id;
            const isDeleting = deletingId === entry.analysis_id;
            return (
              <li
                key={entry.analysis_id}
                className="rounded-2xl border border-slate-200 bg-white p-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <h2 className="break-words text-base font-semibold text-slate-900">
                      <Link
                        to={`/report/${entry.analysis_id}`}
                        className="text-brand-800 underline hover:text-brand-900"
                      >
                        {name}
                      </Link>
                    </h2>
                    <p className="mt-1 text-xs text-slate-600">
                      Created {formatDate(entry.created_at)} · Expires{" "}
                      {formatDate(entry.expires_at)}
                    </p>
                    <p className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-slate-700">
                      <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-semibold text-slate-800">
                        {typeof entry.score === "number"
                          ? `Score ${entry.score}/100${entry.score_label ? ` · ${entry.score_label}` : ""}`
                          : "Limited assessment (no numeric score)"}
                      </span>
                      <span>
                        Coverage {formatPercent(entry.coverage_percent)} ·{" "}
                        {formatProvider(entry.actual_provider)}
                      </span>
                      {entry.fallback_flag && (
                        <span className="rounded-full bg-amber-100 px-2.5 py-0.5 font-semibold text-amber-900">
                          Deterministic fallback
                        </span>
                      )}
                    </p>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    <Link
                      to={`/report/${entry.analysis_id}`}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50"
                    >
                      Open report
                    </Link>
                    {!isConfirming && (
                      <button
                        type="button"
                        onClick={() => {
                          setConfirmId(entry.analysis_id);
                          setError("");
                          setMessage("");
                        }}
                        className="rounded-lg border border-rose-300 bg-white px-3 py-2 text-sm font-semibold text-rose-800 hover:bg-rose-50"
                      >
                        Delete
                      </button>
                    )}
                  </div>
                </div>

                {isConfirming && (
                  <div
                    role="alertdialog"
                    aria-labelledby={`delete-title-${entry.analysis_id}`}
                    aria-describedby={`delete-desc-${entry.analysis_id}`}
                    className="mt-4 rounded-xl border border-rose-300 bg-rose-50 p-4"
                  >
                    <h3
                      id={`delete-title-${entry.analysis_id}`}
                      className="text-sm font-bold text-rose-900"
                    >
                      Delete “{name}”?
                    </h3>
                    <p
                      id={`delete-desc-${entry.analysis_id}`}
                      className="mt-1 text-sm text-rose-900"
                    >
                      This removes the report from the server and from this browser. It
                      cannot be undone.
                    </p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => handleDelete(entry)}
                        disabled={isDeleting}
                        className="rounded-lg bg-rose-700 px-3 py-2 text-sm font-semibold text-white hover:bg-rose-800 disabled:opacity-60"
                      >
                        {isDeleting ? "Deleting…" : "Yes, delete report"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmId(null)}
                        disabled={isDeleting}
                        className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
