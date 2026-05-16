"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { CoachRow } from "@/lib/types";
import { ConfidenceBar } from "./ConfidenceBar";

export function Leaderboard() {
  const params = useSearchParams();
  const seasonParam = params.get("season");
  const season = seasonParam ? parseInt(seasonParam, 10) : null;

  const [rows, setRows] = useState<CoachRow[] | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setRows(null);
    setErr(null);
    const file = season === null ? "/data/coaches/all.json" : `/data/coaches/${season}.json`;
    fetch(file)
      .then((r) => {
        if (!r.ok) throw new Error(`status ${r.status}`);
        return r.json();
      })
      .then((d: CoachRow[]) => {
        if (!cancelled) setRows(d);
      })
      .catch((e) => {
        if (!cancelled) setErr(e instanceof Error ? e.message : "load failed");
      });
    return () => {
      cancelled = true;
    };
  }, [season]);

  if (err) {
    return (
      <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
        Could not load leaderboard: <span className="mono">{err}</span>
      </div>
    );
  }
  if (!rows) {
    return <p className="text-slate-400 text-sm mono">loading…</p>;
  }
  if (!rows.length) {
    return <p className="text-slate-500 text-sm">No coaches matched this filter.</p>;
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
              ? `/coach/${encodeURIComponent(r.slug)}?season=${season}`
              : `/coach/${encodeURIComponent(r.slug)}`;
            const puntShouldGo = Math.max(0, r.rec_go - r.n_go);
            return (
              <tr
                key={`${r.coach}-${r.team ?? ""}-${i}`}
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
