function getScoreColor(score) {
  if (score >= 85) return { ring: "#16a34a", text: "text-emerald-700", bg: "bg-emerald-50" };
  if (score >= 65) return { ring: "#2c8d75", text: "text-brand-700", bg: "bg-brand-50" };
  if (score >= 40) return { ring: "#f59e0b", text: "text-amber-700", bg: "bg-amber-50" };
  return { ring: "#dc2626", text: "text-rose-700", bg: "bg-rose-50" };
}

export default function ScoreGauge({ score, label }) {
  const { ring, text, bg } = getScoreColor(score);
  const circumference = 2 * Math.PI * 54;
  const offset = circumference - (score / 100) * circumference;

  return (
    <div className={`flex flex-col items-center gap-3 rounded-2xl ${bg} p-6`}>
      <div className="relative h-40 w-40">
        <svg viewBox="0 0 120 120" className="h-40 w-40 -rotate-90">
          <circle cx="60" cy="60" r="54" fill="none" stroke="#e2e8f0" strokeWidth="12" />
          <circle
            cx="60"
            cy="60"
            r="54"
            fill="none"
            stroke={ring}
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            style={{ transition: "stroke-dashoffset 0.8s ease" }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={`text-4xl font-extrabold ${text}`}>{score}</span>
          <span className="text-xs text-slate-500">/ 100</span>
        </div>
      </div>
      <p className={`font-semibold ${text}`}>{label}</p>
    </div>
  );
}
