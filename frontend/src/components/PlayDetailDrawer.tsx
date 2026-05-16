"use client";

import { useEffect, useState } from "react";
import { PlayRow, WpCurve as WpCurveData } from "@/lib/types";
import { getApiBase } from "@/lib/api";
import { fmtDecision, fmtFieldPos, fmtClock } from "@/lib/format";
import { WpCurve } from "./WpCurve";

export function PlayDetailDrawer({
  play,
  onClose,
}: {
  play: PlayRow;
  onClose: () => void;
}) {
  const [curve, setCurve] = useState<WpCurveData | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    setCurve(null);
    setErr(null);
    const ctrl = new AbortController();
    fetch(
      `${getApiBase()}/wp-curve?game_id=${encodeURIComponent(play.game_id)}&play_id=${play.play_id}&window=12`,
      { signal: ctrl.signal },
    )
      .then((r) => {
        if (!r.ok) throw new Error(`status ${r.status}`);
        return r.json();
      })
      .then((d) => setCurve(d))
      .catch((e) => {
        if (e.name !== "AbortError") setErr(e.message);
      });
    return () => ctrl.abort();
  }, [play.play_id, play.game_id]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const opts: { key: "go" | "punt" | "fg"; label: string; wp: number }[] = [
    { key: "go", label: "Go for it", wp: play.e_wp_go },
    { key: "punt", label: "Punt", wp: play.e_wp_punt },
    { key: "fg", label: "Field goal", wp: play.e_wp_fg },
  ];
  const maxWp = Math.max(...opts.map((o) => o.wp));

  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center bg-slate-900/60">
      <div className="w-full sm:max-w-2xl bg-white rounded-t-2xl sm:rounded-2xl shadow-xl max-h-[92vh] overflow-y-auto">
        <div className="p-5 border-b border-slate-200 flex items-start justify-between gap-4">
          <div>
            <div className="text-xs text-slate-500 mono uppercase tracking-wide">
              {play.posteam} vs {play.defteam} · Week {play.week}, {play.season}
            </div>
            <h2 className="text-lg font-semibold mt-1">
              Q{play.qtr} {fmtClock(play.game_seconds_remaining)} · 4th &amp; {play.ydstogo}
              {" "}at {fmtFieldPos(play.yardline_100, play.posteam, play.defteam)}
            </h2>
            <p className="text-sm text-slate-600 mt-1">{play.desc}</p>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-700 text-xl leading-none"
            aria-label="Close"
          >
            ×
          </button>
        </div>

        <div className="p-5 space-y-5">
          <div>
            <h3 className="text-xs uppercase tracking-wide text-slate-500 mb-2">
              Win-probability surrounding plays ({play.posteam}&apos;s POV)
            </h3>
            {curve ? (
              <WpCurve data={curve} focalOffense={curve.focal_offense} />
            ) : err ? (
              <p className="text-xs text-amber-700">WP curve unavailable: {err}</p>
            ) : (
              <div className="h-56 flex items-center justify-center text-xs text-slate-400">
                loading WP curve…
              </div>
            )}
          </div>

          <div>
            <h3 className="text-xs uppercase tracking-wide text-slate-500 mb-2">
              Model recommendation
            </h3>
            <div className="space-y-2">
              {opts.map((o) => {
                const isRec = o.key === play.recommendation;
                const isActual = o.key === play.actual_decision;
                const pct = o.wp / Math.max(0.001, maxWp);
                return (
                  <div key={o.key}>
                    <div className="flex items-center justify-between text-sm">
                      <div className="flex items-center gap-2">
                        <span className={isRec ? "font-medium" : ""}>{o.label}</span>
                        {isRec && (
                          <span className="text-[10px] bg-emerald-100 text-emerald-700 px-1.5 py-0.5 rounded">
                            best
                          </span>
                        )}
                        {isActual && (
                          <span className="text-[10px] bg-slate-200 text-slate-700 px-1.5 py-0.5 rounded">
                            actual
                          </span>
                        )}
                      </div>
                      <span className="mono text-slate-600">
                        {(o.wp * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="h-2 w-full bg-slate-100 rounded-full overflow-hidden mt-1">
                      <div
                        className={
                          isRec
                            ? "h-full bg-emerald-500"
                            : isActual
                            ? "h-full bg-slate-400"
                            : "h-full bg-slate-200"
                        }
                        style={{ width: `${pct * 100}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
            <div className="mt-3 text-xs text-slate-500 grid grid-cols-2 gap-x-4 gap-y-1">
              <div>
                P(convert): <span className="mono">{(play.p_convert * 100).toFixed(1)}%</span>
              </div>
              <div>
                P(make FG): <span className="mono">{(play.p_make_fg * 100).toFixed(1)}%</span>
              </div>
              <div>
                Expected net punt:{" "}
                <span className="mono">{play.expected_net_punt.toFixed(1)} yds</span>
              </div>
              <div>
                Cost of actual:{" "}
                <span className="mono">
                  {(play.wp_loss * 100).toFixed(1)}pp
                </span>
              </div>
            </div>
          </div>

          <div className="text-xs text-slate-500">
            Outcome:{" "}
            {play.actual_decision === "go" && play.fourth_down_converted
              ? `converted, gained ${play.yards_gained ?? 0}`
              : play.actual_decision === "go"
              ? "failed to convert"
              : play.actual_decision === "fg"
              ? `FG ${play.field_goal_result ?? "—"}`
              : `punted (net ~${play.expected_net_punt.toFixed(0)} yds)`}
          </div>
        </div>
      </div>
    </div>
  );
}
