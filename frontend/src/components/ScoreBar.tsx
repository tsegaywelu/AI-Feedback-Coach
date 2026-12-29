/** A visual bar. The score is always also shown as text, so the bar is hidden from screen readers. */
export default function ScoreBar({ value, max }: { value: number; max: number }) {
  const percent = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;
  const color = percent < 50 ? "bg-red-600" : percent < 75 ? "bg-amber-500" : "bg-emerald-600";
  return (
    <div aria-hidden="true" className="h-2 w-full rounded-full bg-slate-200">
      <div className={`h-2 rounded-full ${color}`} style={{ width: `${percent}%` }} />
    </div>
  );
}

export function formatScore(value: number): string {
  return Number.isInteger(value) ? String(value) : value.toFixed(1);
}
