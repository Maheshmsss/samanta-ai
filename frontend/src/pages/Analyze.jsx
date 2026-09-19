import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { analyzeFile, analyzeText, ApiError } from "../api/client";
import { useAnalysis } from "../context/AnalysisContext";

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

export default function Analyze() {
  const [mode, setMode] = useState("text"); // "text" | "file"
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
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
      const result = mode === "text" ? await analyzeText(text) : await analyzeFile(file);
      setAnalysis(result);
      navigate("/results");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("We couldn't reach the server. Please check your connection and try again.");
      }
    } finally {
      setLoading(false);
    }
  }

  function handleFileChange(e) {
    const selected = e.target.files?.[0];
    setFile(selected || null);
    setError("");
  }

  function handleDrop(e) {
    e.preventDefault();
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) {
      setFile(dropped);
      setMode("file");
      setError("");
    }
  }

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-12">
      <h1 className="text-3xl font-bold text-slate-900">Analyze a Document</h1>
      <p className="mt-2 text-slate-600">
        Upload a PDF notice, or paste the text of one below. Samanta AI will look for
        accessibility barriers in the document — not in you.
      </p>

      <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
        <strong>Privacy note:</strong> Please don't upload documents containing other people's
        personal data. This is a prototype for demonstration purposes.
      </div>

      <div className="mt-8 flex gap-2">
        <button
          type="button"
          onClick={() => setMode("text")}
          className={`px-4 py-2 rounded-lg text-sm font-semibold ${
            mode === "text" ? "bg-brand-600 text-white" : "bg-white text-slate-600 border border-slate-200"
          }`}
        >
          Paste text
        </button>
        <button
          type="button"
          onClick={() => setMode("file")}
          className={`px-4 py-2 rounded-lg text-sm font-semibold ${
            mode === "file" ? "bg-brand-600 text-white" : "bg-white text-slate-600 border border-slate-200"
          }`}
        >
          Upload PDF
        </button>
      </div>

      <form onSubmit={handleSubmit} className="mt-4">
        {mode === "text" ? (
          <div>
            <label htmlFor="doc-text" className="sr-only">Document text</label>
            <textarea
              id="doc-text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={10}
              placeholder="Paste the notice, scholarship announcement, or instructions here..."
              className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm focus:border-brand-500 focus:ring-brand-500"
            />
            <div className="mt-2 flex flex-wrap gap-2">
              <span className="text-xs text-slate-500 self-center">Try a sample:</span>
              {Object.entries(DEMO_SNIPPETS).map(([label, snippet]) => (
                <button
                  key={label}
                  type="button"
                  onClick={() => setText(snippet)}
                  className="text-xs px-2.5 py-1 rounded-full bg-slate-100 text-slate-600 hover:bg-slate-200"
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
            className="rounded-xl border-2 border-dashed border-slate-300 bg-white p-8 text-center"
          >
            <input
              ref={fileInputRef}
              type="file"
              accept="application/pdf"
              onChange={handleFileChange}
              className="hidden"
              id="pdf-upload"
            />
            <p className="text-slate-600 text-sm mb-3">Drag and drop a PDF here, or</p>
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="rounded-lg bg-slate-100 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-200"
            >
              Choose a file
            </button>
            {file && (
              <p className="mt-4 text-sm text-slate-700">
                Selected: <span className="font-medium">{file.name}</span>{" "}
                <span className="text-slate-400">({Math.round(file.size / 1024)} KB)</span>
              </p>
            )}
            <p className="mt-3 text-xs text-slate-400">PDF only, up to 10MB. Text-based PDFs work best.</p>
          </div>
        )}

        {error && (
          <div className="mt-4 rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={!canSubmit || loading}
          className="mt-6 w-full sm:w-auto inline-flex items-center justify-center rounded-xl bg-brand-600 px-6 py-3 text-white font-semibold shadow-sm hover:bg-brand-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? (
            <span className="flex items-center gap-2">
              <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
              </svg>
              Analyzing...
            </span>
          ) : (
            "Analyze Document"
          )}
        </button>
      </form>
    </div>
  );
}
