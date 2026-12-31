import {
  formatCategory,
  formatCheckOutcome,
  formatCheckStatus,
  formatPercent,
} from "../utils/format";

const OUTCOME_STYLES = {
  barrier: "bg-rose-50 text-rose-800 ring-1 ring-rose-200",
  pass: "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200",
  unavailable: "bg-slate-100 text-slate-700 ring-1 ring-slate-300",
};

export default function CoveragePanel({
  coveragePercent = 0,
  assessedChecks = 0,
  totalChecks = 12,
  coverageStatus = "limited",
  checks = [],
}) {
  const numericCoverage = Number.isFinite(Number(coveragePercent))
    ? Math.max(0, Math.min(100, Number(coveragePercent)))
    : 0;
  const limited = numericCoverage < 70 || coverageStatus === "limited";
  const statusLabel =
    coverageStatus === "complete"
      ? "Complete"
      : coverageStatus === "partial"
        ? "Partial"
        : "Limited";

  return (
    <section
      aria-labelledby="coverage-heading"
      className="rounded-2xl border border-slate-200 bg-white p-6 print:border-slate-300"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="coverage-heading" className="text-lg font-bold text-slate-900">
          Assessment coverage
        </h2>
        <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
          {statusLabel} · {formatPercent(numericCoverage)}
        </span>
      </div>

      <p className="mt-2 text-sm text-slate-600">
        {assessedChecks} of {totalChecks} registered checks were assessed for this document.
      </p>

      <div
        className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-slate-200"
        role="progressbar"
        aria-label="Assessment coverage"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow={Math.round(numericCoverage)}
        aria-valuetext={`${formatPercent(numericCoverage)} of registered checks assessed`}
      >
        <div
          className={`h-full rounded-full ${limited ? "bg-amber-500" : "bg-brand-600"}`}
          style={{ width: `${numericCoverage}%` }}
        />
      </div>

      {limited ? (
        <div className="mt-4 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          <p>
            <strong>Limited assessment.</strong> Coverage is below 70%, so no numeric
            accessibility score is issued. Checks marked “Not assessed” or “Unable to
            determine” are excluded from deductions and from the score gate.
          </p>
        </div>
      ) : coverageStatus === "complete" ? (
        <p className="mt-4 text-sm text-slate-600">
          All {totalChecks} registered checks were assessed. A score of 100 is only possible
          at complete coverage.
        </p>
      ) : (
        <p className="mt-4 text-sm text-slate-600">
          Coverage is at least 70%, so a score is shown, but some checks could not be
          assessed. A score of 100 requires complete coverage.
        </p>
      )}

      {checks.length > 0 && (
        <div className="mt-5">
          <h3 className="text-sm font-semibold text-slate-900">Registered checks</h3>
          <ul className="mt-2 grid gap-2 sm:grid-cols-2">
            {checks.map((check) => (
              <li
                key={check.check_id}
                className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
              >
                <div className="flex flex-wrap items-center justify-between gap-1">
                  <span className="font-medium text-slate-800">
                    {check.label || check.check_id}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                      OUTCOME_STYLES[check.outcome] || OUTCOME_STYLES.unavailable
                    }`}
                  >
                    {formatCheckOutcome(check.outcome)}
                  </span>
                </div>
                <p className="mt-0.5 text-xs text-slate-600">
                  {formatCategory(check.category)} · {formatCheckStatus(check.status)}
                </p>
                {check.detail && (
                  <p className="mt-1 text-xs text-slate-600">{check.detail}</p>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
