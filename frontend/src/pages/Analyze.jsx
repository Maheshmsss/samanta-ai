import { useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { analyzeFile, analyzeText, ApiError } from "../api/client";
import { useAnalysis } from "../hooks/useAnalysis";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { addHistoryEntry } from "../utils/reportStore";

const DEMO_SNIPPETS = {
  "Complicated notice": (
    "Applicants shall furnish the requisite documentation through the designated " +
    "digital portal within the stipulated period, notwithstanding any prior " +
    "communications hereinabove referenced."
  ),
  "Simple notice": (
    "Students must upload the required documents on the website before the deadline. " +
    "Call 1800-000-000 or email help@example.gov if you need help. You can also visit " +
    "the office in person."
  ),
};

function isPdfFile(file) {
  return Boolean(file) && /\.pdf$/i.test(file.name || "");
}

export default function Analyze() {
  useDocumentTitle("Analyze a document");
  const location = useLocation();
  const notice = location.state?.notice;
  const [mode, setMode] = useState("text"); // "text" | "file"
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [fileError, setFileError] = useState("");
  const fileInputRef = useRef(null);
  const navigate = useNavigate();
  const { setAnalysis } = useAnalysis();

  const canSubmit = mode === "text" ? text.trim().length > 0 : !!file;

  async function handleSubmit(e) {
    e.preventDefault();
    if (!canSubmit || loading) return;
    setError("");
    setLoading(true);
    try {
      const result =
        mode === "text" ? await analyzeText(text) : await analyzeFile(file);
      if (!result || !result.capability_token || !result.analysis_id) {
        setError(
          "The report could not be saved for reopening because no access key was returned. Please try again.",
        );
        return;
      }
      addHistoryEntry(result);
      setAnalysis(result);
      navigate(`/report/${result.analysis_id}`);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError(
          "We couldn't reach the server. Please check your connection and try again.",
        );
      }
    } finally {
      setLoading(false);
    }
  }

  function selectFile(selected) {
    if (!selected) {
      setFile(null);
      setFileError("");
      return;
    }
    if (!isPdfFile(selected)) {
      setFile(null);
      setFileError("Only PDF files are supported. Please choose a .pdf file or paste text instead.");
      if (fileInputRef.current) fileInputRef.current.value = "";
      return;
    }
    setFile(selected);
    setFileError("");
    setError("");
  }

  function handleFileChange(e) {
    selectFile(e.target.files?.[0] || null);
  }

  function handleDrop(e) {
    e.preventDefault();
    const dropped = e.dataTransfer?.files?.[0] || null;
    if (dropped) {
      setMode("file");
      selectFile(dropped);
    }
  }

  function removeFile() {
    setFile(null);
    setFileError("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <h1 className="text-3xl font-bold text-slate-900">Analyze a Document</h1>
      <p className="mt-2 text-slate-700">
        Upload a PDF notice, or paste the text of one below. Samanta AI will look for
        accessibility barriers in the document — not in you.
      </p>

      {notice && (
        <div
          role="status"
          className="mt-6 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900"
        >
          {notice}
        </div>
      )}

      <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
        <p>
          <strong>Privacy note:</strong> Please don&apos;t upload documents containing other
          people&apos;s personal data. Reports are anonymous, but the extracted text and
          findings are stored so the report can be reopened.
        </p>
        <p className="mt-1">
          A one-time access key is saved in this browser so the report survives a refresh.
          Reports expire after 24 hours by default and can be deleted at any time from the
          report page. Clearing this browser&apos;s storage removes your access to the report.
        </p>
      </div>

      <div className="mt-8 flex flex-wrap gap-2" role="group" aria-label="Input method">
        <button
          type="button"
          onClick={() => setMode("text")}
          aria-pressed={mode === "text"}
          disabled={loading}
          className={`rounded-lg px-4 py-2 text-sm font-semibold ${
            mode === "text"
              ? "bg-brand-600 text-white"
              : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
          }`}
        >
          Paste text
        </button>
        <button
          type="button"
          onClick={() => setMode("file")}
          aria-pressed={mode === "file"}
          disabled={loading}
          className={`rounded-lg px-4 py-2 text-sm font-semibold ${
            mode === "file"
              ? "bg-brand-600 text-white"
              : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
          }`}
        >
          Upload PDF
        </button>
      </div>

      <form onSubmit={handleSubmit} className="mt-4" noValidate>
        {mode === "text" ? (
          <div>
            <label htmlFor="doc-text" className="mb-1 block text-sm font-medium text-slate-800">
              Document text
            </label>
            <textarea
              id="doc-text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={10}
              disabled={loading}
              placeholder="Paste the notice, scholarship announcement, or instructions here..."
              className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600"
            />
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <span className="self-center text-xs text-slate-600">Try a sample:</span>
              {Object.entries(DEMO_SNIPPETS).map(([label, snippet]) => (
                <button
                  key={label}
                  type="button"
                  onClick={() => setText(snippet)}
                  disabled={loading}
                  className="rounded-full bg-slate-100 px-2.5 py-1 text-xs text-slate-700 hover:bg-slate-200"
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div>
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
              className="rounded-xl border-2 border-dashed border-slate-300 bg-white p-8 text-center"
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="application/pdf,.pdf"
                onChange={handleFileChange}
                className="sr-only"
                id="pdf-upload"
                disabled={loading}
              />
              <p className="mb-3 text-sm text-slate-700">
                Drag and drop a PDF here, or choose a file.
              </p>
              <label
                htmlFor="pdf-upload"
                className="inline-block cursor-pointer rounded-lg bg-slate-100 px-4 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-200 focus-within:ring-2 focus-within:ring-brand-600"
              >
                Choose a PDF file
              </label>
              {file && (
                <p className="mt-4 text-sm text-slate-800">
                  Selected: <span className="font-medium">{file.name}</span>{" "}
                  <span className="text-slate-600">({Math.max(1, Math.round(file.size / 1024))} KB)</span>{" "}
                  <button
                    type="button"
                    onClick={removeFile}
                    className="ml-2 rounded px-1.5 py-0.5 text-xs font-semibold text-rose-800 underline hover:bg-rose-50"
                  >
                    Remove file
                  </button>
                </p>
              )}
              <p className="mt-3 text-xs text-slate-600">
                PDF only, text-based PDFs work best. The server enforces the size and page
                limits.
              </p>
            </div>
            {fileError && (
              <p
                role="alert"
                className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
              >
                {fileError}
              </p>
            )}
          </div>
        )}

        {error && (
          <p
            role="alert"
            className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
          >
            {error}
          </p>
        )}

        <div className="mt-6 flex flex-wrap items-center gap-4">
          <button
            type="submit"
            disabled={!canSubmit || loading}
            className="inline-flex items-center justify-center rounded-xl bg-brand-600 px-6 py-3 font-semibold text-white shadow-sm transition-colors hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <span className="flex items-center gap-2">
                <svg
                  className="h-4 w-4 animate-spin"
                  viewBox="0 0 24 24"
                  fill="none"
                  aria-hidden="true"
                >
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z"
                  />
                </svg>
                Analyzing…
              </span>
            ) : (
              "Analyze Document"
            )}
          </button>
          <span role="status" aria-live="polite" className="text-sm text-slate-700">
            {loading ? "Analyzing the document. This can take a few seconds." : ""}
          </span>
        </div>
      </form>

      <p className="mt-8 text-sm text-slate-700">
        Already analyzed something?{" "}
        <Link to="/history" className="font-semibold text-brand-800 underline hover:text-brand-900">
          Open your saved reports
        </Link>
        .
      </p>
    </div>
  );
}
