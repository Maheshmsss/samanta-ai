import SeverityBadge from "./SeverityBadge";
import { formatCategory } from "../utils/format";

export default function BarrierCard({ barrier }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-brand-700">
          {formatCategory(barrier.category)}
        </span>
        <SeverityBadge severity={barrier.severity} />
      </div>
      <h3 className="font-semibold text-slate-900 mb-1">{barrier.title}</h3>
      <p className="text-sm text-slate-600 mb-3">{barrier.description}</p>

      {barrier.evidence && (
        <div className="mb-3 rounded-lg bg-slate-50 border border-slate-100 px-3 py-2">
          <p className="text-xs font-medium text-slate-500 mb-0.5">Evidence</p>
          <p className="text-sm text-slate-700">{barrier.evidence}</p>
        </div>
      )}

      {barrier.recommendation && (
        <div className="rounded-lg bg-brand-50 border border-brand-100 px-3 py-2">
          <p className="text-xs font-medium text-brand-700 mb-0.5">Recommendation</p>
          <p className="text-sm text-brand-900">{barrier.recommendation}</p>
        </div>
      )}
    </div>
  );
}
