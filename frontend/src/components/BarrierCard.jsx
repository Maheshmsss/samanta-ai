import { useId } from "react";
import SeverityBadge from "./SeverityBadge";
import ImprovementPanel from "./ImprovementPanel";
import {
  formatAssessmentStatus,
  formatCategory,
  formatDetectionMethod,
  formatEvidenceStrength,
} from "../utils/format";

const STATUS_STYLES = {
  observed: "bg-slate-100 text-slate-800 ring-1 ring-slate-300",
  inferred: "bg-slate-100 text-slate-800 ring-1 ring-slate-300",
  not_assessed: "bg-amber-50 text-amber-900 ring-1 ring-amber-300",
  unable_to_determine: "bg-amber-50 text-amber-900 ring-1 ring-amber-300",
};

export default function BarrierCard({ barrier, analysisId, token }) {
  const headingId = useId();
  const references = Array.isArray(barrier.guideline_references)
    ? barrier.guideline_references
    : [];

  return (
    <article
      aria-labelledby={headingId}
      className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm print:break-inside-avoid print:shadow-none"
    >
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wide text-brand-700">
          {formatCategory(barrier.category)}
        </span>
        <div className="flex flex-wrap items-center gap-1.5">
          <span
            className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold ${
              STATUS_STYLES[barrier.assessment_status] || STATUS_STYLES.inferred
            }`}
          >
            {formatAssessmentStatus(barrier.assessment_status)}
          </span>
          <SeverityBadge severity={barrier.severity} />
        </div>
      </div>

      <h3 id={headingId} className="mb-1 text-base font-semibold text-slate-900">
        {barrier.title}
      </h3>
      <p className="mb-3 text-sm text-slate-700">{barrier.description}</p>

      <p className="mb-3 flex flex-wrap gap-1.5 text-xs text-slate-700">
        <span className="rounded-full bg-slate-50 px-2.5 py-1 ring-1 ring-slate-200">
          {formatEvidenceStrength(barrier.evidence_strength)}
        </span>
        <span className="rounded-full bg-slate-50 px-2.5 py-1 ring-1 ring-slate-200">
          Source: {formatDetectionMethod(barrier.detection_method)}
        </span>
        {barrier.location && (
          <span className="rounded-full bg-slate-50 px-2.5 py-1 ring-1 ring-slate-200">
            Location: {barrier.location}
          </span>
        )}
        {barrier.check_id && (
          <span className="rounded-full bg-slate-50 px-2.5 py-1 font-mono ring-1 ring-slate-200">
            {barrier.check_id}
          </span>
        )}
      </p>

      {barrier.evidence && (
        <div className="mb-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
          <p className="mb-0.5 text-xs font-medium text-slate-600">Evidence from the document</p>
          <p className="text-sm text-slate-800">{barrier.evidence}</p>
        </div>
      )}

      {barrier.recommendation && (
        <div className="rounded-lg border border-brand-200 bg-brand-50 px-3 py-2">
          <p className="mb-0.5 text-xs font-medium text-brand-800">Recommendation</p>
          <p className="text-sm text-brand-900">{barrier.recommendation}</p>
        </div>
      )}

      {references.length > 0 && (
        <div className="mt-3">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Samanta guidance referenced
          </h4>
          <ul className="mt-1 space-y-1 text-xs text-slate-700">
            {references.map((reference) => (
              <li key={reference.key} title={reference.source || undefined}>
                <span className="font-mono font-semibold">[{reference.key}]</span>{" "}
                {reference.title}{" "}
                <span className="text-slate-500">
                  (v{reference.version ?? 1} ·{" "}
                  {reference.guidance_type === "samanta_guidance"
                    ? "Samanta guidance"
                    : reference.guidance_type}
                  )
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {analysisId && token && (
        <ImprovementPanel
          analysisId={analysisId}
          token={token}
          findingId={barrier.finding_id}
        />
      )}
    </article>
  );
}
