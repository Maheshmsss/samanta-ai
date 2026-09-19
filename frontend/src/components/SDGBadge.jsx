export default function SDGBadge({ compact = false }) {
  if (compact) {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-[#dd1367] text-white text-xs font-semibold px-3 py-1">
        SDG 10 · Reduced Inequalities
      </span>
    );
  }
  return (
    <div className="inline-flex items-center gap-3 rounded-2xl bg-[#dd1367] text-white px-4 py-3 shadow-sm">
      <div className="h-10 w-10 rounded-lg bg-white/20 flex items-center justify-center font-extrabold text-lg">
        10
      </div>
      <div>
        <p className="font-bold leading-tight">SDG 10</p>
        <p className="text-xs leading-tight text-white/90">Reduced Inequalities</p>
      </div>
    </div>
  );
}
