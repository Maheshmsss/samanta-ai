const styles = {
  low: "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200",
  medium: "bg-amber-50 text-amber-700 ring-1 ring-amber-200",
  high: "bg-rose-50 text-rose-700 ring-1 ring-rose-200",
};

const labels = {
  low: "Low",
  medium: "Medium",
  high: "High",
};

export default function SeverityBadge({ severity }) {
  const key = (severity || "").toLowerCase();
  const style = styles[key] || "bg-slate-100 text-slate-600 ring-1 ring-slate-200";
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold ${style}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      Severity: {labels[key] || severity}
    </span>
  );
}
