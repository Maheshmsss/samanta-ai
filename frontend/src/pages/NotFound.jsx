import { Link } from "react-router-dom";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

export default function NotFound() {
  useDocumentTitle("Page not found");
  return (
    <div className="mx-auto max-w-2xl px-4 py-16 sm:px-6">
      <h1 className="text-3xl font-bold text-slate-900">Page not found</h1>
      <p className="mt-3 text-slate-600">
        The page you were looking for does not exist. You can analyze a document or open
        one of your saved reports instead.
      </p>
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
          View saved reports
        </Link>
      </div>
    </div>
  );
}
