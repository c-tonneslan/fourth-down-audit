/**
 * A horizontal CI bar showing point estimate (dot) and 5th-95th percentile range.
 * Centered around zero so positive (bad) goes right, negative (favorable) goes left.
 */
export function ConfidenceBar({
  point,
  lo,
  hi,
  minDomain,
  maxDomain,
}: {
  point: number;
  lo: number;
  hi: number;
  minDomain: number;
  maxDomain: number;
}) {
  const range = maxDomain - minDomain;
  const toPct = (v: number) => ((v - minDomain) / range) * 100;
  const left = Math.max(0, toPct(lo));
  const right = Math.min(100, toPct(hi));
  const pt = Math.max(0, Math.min(100, toPct(point)));
  return (
    <div className="relative h-3 w-full bg-slate-100 rounded-full">
      <div
        className="absolute top-0 h-3 rounded-full bg-slate-300"
        style={{ left: `${left}%`, width: `${Math.max(0.5, right - left)}%` }}
      />
      <div
        className="absolute top-1/2 -translate-y-1/2 h-3 w-1 bg-slate-900"
        style={{ left: `calc(${pt}% - 2px)` }}
      />
    </div>
  );
}
