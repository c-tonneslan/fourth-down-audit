"use client";

import { useMemo } from "react";
import { useSearchParams } from "next/navigation";
import { PlayRow } from "@/lib/types";
import { PlayList } from "./PlayList";

export function CoachDetailView({ plays }: { plays: PlayRow[] }) {
  const params = useSearchParams();
  const season = params.get("season");
  const situation = params.get("situation");
  const decision = params.get("decision");

  const filtered = useMemo(() => {
    let out = plays;
    if (season) {
      const s = parseInt(season, 10);
      out = out.filter((p) => p.season === s);
    }
    if (situation) {
      out = out.filter((p) => {
        if (situation === "red_zone") return p.red_zone === 1;
        if (situation === "two_minute_drill") return p.two_minute_drill === 1;
        if (situation === "own_territory") return p.own_territory === 1;
        if (situation === "fg_range") return p.fg_range === 1;
        return true;
      });
    }
    if (decision) {
      out = out.filter((p) => p.actual_decision === decision);
    }
    return out;
  }, [plays, season, situation, decision]);

  const totalLoss = filtered.reduce((s, p) => s + p.wp_loss, 0);
  const agreeRate =
    filtered.length === 0
      ? 0
      : filtered.filter((p) => p.agreed === 1).length / filtered.length;

  return (
    <>
      <div className="flex flex-wrap items-center gap-6 text-sm text-slate-600 border-y border-slate-200 py-3">
        <span>
          <span className="mono">{filtered.length}</span> plays
        </span>
        <span>
          total WP lost <span className="mono">{totalLoss.toFixed(2)}</span>
        </span>
        <span>
          agreement <span className="mono">{(agreeRate * 100).toFixed(0)}%</span>
        </span>
      </div>
      {filtered.length ? (
        <PlayList plays={filtered} />
      ) : (
        <p className="text-sm text-slate-500">No plays matched these filters.</p>
      )}
    </>
  );
}
