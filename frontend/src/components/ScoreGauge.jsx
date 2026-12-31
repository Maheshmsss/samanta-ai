import { formatPercent } from "../utils/format";

function getScoreColor(score) {
  if (score >= 85) return { ring: "#15803d", text: "text-emerald-800", bg: "bg-emerald-50" };
  if (score >= 65) return { ring: "#20705d", text: "text-brand-800", bg: "bg-brand-50" };
  if (score >= 40) return { ring: "#b45309", text: "text-amber-800", bg: "bg-amber-50" };
  return { ring: "#b91c1c", text: "text-rose-800", bg: "bg-rose-50" };
}

export default function ScoreGauge({ score, label, coveragePercent, coverageStatus }) {
  const hasNumericScore = typeof score === "number" && Number.isFinite(score);
  const color = hasNumericScore
    ? getScoreColor(score)
    : { ring: "#64748b", text: "text-slate-800", bg: "bg-slate-100" };
  const circumference = 2 * Math.PI * 54;
  const offset = hasNumericScore
    ? circumference - (Math.max(0, Math.min(100, score)) / 100) * circumference
    : circumference;

  const accessibleLabel = hasNumericScore
    ? `Accessibility score: ${score} out of 100. ${label || ""}`
    : `Limited assessment. No numeric score was issued because assessment coverage is ${formatPercent(
        coveragePercent,
      )}, below 70%.`;

  return (
    <div className={`flex flex-col items-center gap-3 rounded-2xl ${color.bg} p-6 text-center`}>
      <div className="relative h-40 w-40" role="img" aria-label={accessibleLabel}>
        <svg viewBox="0 0 120 120" className="h-40 w-40 -rotate-90" aria-hidden="true" focusable="false">
          <circle cx="60" cy="60" r="54" fill="none" stroke="#cbd5e1" strokeWidth="12" />
          {hasNumericScore ? (
            <circle
              cx="60"
              cy="60"
              r="54"
              fill="none"
              stroke={color.ring}
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              style={{ transition: "stroke-dashoffset 0.8s ease" }}
            />
          ) : (
            <circle
              cx="60"
              cy="60"
              r="54"
              fill="none"
              stroke={color.ring}
              strokeWidth="12"
              strokeDasharray="4 9"
            />
          )}
        </svg>
        <div
          className="absolute inset-0 flex flex-col items-center justify-center"
          aria-hidden="true"
        >
          <span className={`text-4xl font-extrabold ${color.text}`}>
            {hasNumericScore ? score : "—"}
          </span>
          {hasNumericScore && <span className="text-xs text-slate-600">/ 100</span>}
        </div>
      </div>
      <p className={`font-semibold ${color.text}`}>
        {hasNumericScore ? label : "Limited assessment"}
      </p>
      {!hasNumericScore && (
        <p className="text-xs text-slate-700">
          Coverage {formatPercent(coveragePercent)} — no numeric score issued.
        </p>
      )}
      {hasNumericScore && coverageStatus !== "complete" && (
        <p className="text-xs text-slate-700">
          Partial coverage: {formatPercent(coveragePercent)} of checks assessed.
        </p>
      )}
    </div>
  );
}
