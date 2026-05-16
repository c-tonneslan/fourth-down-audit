"use client";

import { useState } from "react";
import { PlayRow } from "@/lib/types";
import { fmtDecision, fmtSituation } from "@/lib/format";
import { PlayDetailDrawer } from "./PlayDetailDrawer";

export function PlayList({ plays }: { plays: PlayRow[] }) {
  const [selected, setSelected] = useState<PlayRow | null>(null);
  return (
    <>
      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full text-sm">
          <thead className="text-left text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-4 py-3 font-medium">Week</th>
              <th className="px-4 py-3 font-medium">Situation</th>
              <th className="px-4 py-3 font-medium">Coach chose</th>
              <th className="px-4 py-3 font-medium">Model says</th>
              <th className="px-4 py-3 font-medium text-right">WP lost</th>
              <th className="px-4 py-3 font-medium text-right">Outcome</th>
            </tr>
          </thead>
          <tbody>
            {plays.map((p) => (
              <tr
                key={`${p.game_id}-${p.play_id}`}
                className={`border-b border-slate-100 last:border-0 cursor-pointer hover:bg-slate-50 ${
                  p.agreed ? "" : "bg-amber-50/30"
                }`}
                onClick={() => setSelected(p)}
              >
                <td className="px-4 py-3 mono text-slate-500">{p.week}</td>
                <td className="px-4 py-3">
                  <div className="text-slate-900">{fmtSituation(p)}</div>
                  <div className="text-xs text-slate-500 truncate max-w-md">
                    {p.posteam} vs {p.defteam}
                  </div>
                </td>
                <td className="px-4 py-3">{fmtDecision(p.actual_decision)}</td>
                <td className="px-4 py-3">
                  <span
                    className={
                      p.agreed
                        ? "text-slate-600"
                        : "text-amber-700 font-medium"
                    }
                  >
                    {fmtDecision(p.recommendation)}
                  </span>
                </td>
                <td className="px-4 py-3 text-right mono">
                  {(p.wp_loss * 100).toFixed(1)}pp
                </td>
                <td className="px-4 py-3 text-right text-xs text-slate-500">
                  {outcomeLabel(p)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {selected && (
        <PlayDetailDrawer
          play={selected}
          onClose={() => setSelected(null)}
        />
      )}
    </>
  );
}

function outcomeLabel(p: PlayRow): string {
  if (p.actual_decision === "go") {
    if (p.fourth_down_converted) return `converted (+${p.yards_gained ?? 0})`;
    return "failed";
  }
  if (p.actual_decision === "fg") {
    return p.field_goal_result ?? "—";
  }
  return "punted";
}
