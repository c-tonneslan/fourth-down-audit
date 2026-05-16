import Link from "next/link";
import { CoachRow } from "@/lib/types";
import { ConfidenceBar } from "./ConfidenceBar";

export function Leaderboard({
  rows,
  season,
}: {
  rows: CoachRow[];
  season: number | null;
}) {
  if (!rows.length) {
    return (
      <p className="text-slate-500 text-sm">No coaches matched this filter.</p>
    );
  }
  const allLo = Math.min(...rows.map((r) => r.total_ci_lo));
  const allHi = Math.max(...rows.map((r) => r.total_ci_hi));
  const domainMin = Math.floor(allLo * 10) / 10;
  const domainMax = Math.ceil(allHi * 10) / 10;
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
      <table className="w-full text-sm">
        <thead className="text-left text-slate-500 border-b border-slate-200">
          <tr>
            <th className="px-4 py-3 font-medium">#</th>
            <th className="px-4 py-3 font-medium">Coach</th>
            <th className="px-4 py-3 font-medium">Team</th>
            <th className="px-4 py-3 font-medium text-right">Plays</th>
            <th className="px-4 py-3 font-medium text-right">WP lost</th>
            <th className="px-4 py-3 font-medium">90% CI</th>
            <th className="px-4 py-3 font-medium text-right">Agree</th>
            <th className="px-4 py-3 font-medium text-right">Punt → Go</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => {
            const link = season
              ? `/coach/${encodeURIComponent(r.coach)}?season=${season}`
              : `/coach/${encodeURIComponent(r.coach)}`;
            const puntShouldGo = Math.max(0, r.rec_go - r.n_go);
            return (
              <tr
                key={`${r.coach}-${r.team ?? ""}`}
                className="border-b border-slate-100 last:border-0 hover:bg-slate-50"
              >
                <td className="px-4 py-3 text-slate-400 mono">{i + 1}</td>
                <td className="px-4 py-3">
                  <Link
                    href={link}
                    className="text-slate-900 font-medium hover:underline"
                  >
                    {r.coach}
                  </Link>
                </td>
                <td className="px-4 py-3 text-slate-500">{r.team ?? "—"}</td>
                <td className="px-4 py-3 text-right mono">{r.plays}</td>
                <td className="px-4 py-3 text-right mono font-medium">
                  {r.total_wp_loss.toFixed(2)}
                </td>
                <td className="px-4 py-3 w-48">
                  <ConfidenceBar
                    point={r.total_wp_loss}
                    lo={r.total_ci_lo}
                    hi={r.total_ci_hi}
                    minDomain={domainMin}
                    maxDomain={domainMax}
                  />
                  <div className="text-[10px] text-slate-400 mono mt-1">
                    [{r.total_ci_lo.toFixed(2)}, {r.total_ci_hi.toFixed(2)}]
                  </div>
                </td>
                <td className="px-4 py-3 text-right mono">
                  {(r.agreement_rate * 100).toFixed(0)}%
                </td>
                <td className="px-4 py-3 text-right mono text-slate-500">
                  {puntShouldGo}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
