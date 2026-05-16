"use client";

import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  ReferenceLine,
  ReferenceDot,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { WpCurve as WpCurveData } from "@/lib/types";

export function WpCurve({
  data,
  focalOffense,
}: {
  data: WpCurveData;
  focalOffense: string;
}) {
  const points = data.plays.map((p, i) => ({
    i,
    play_id: p.play_id,
    qtr: p.qtr,
    seconds: p.game_seconds_remaining,
    wp: p.wp_focal,
    desc: p.desc,
    is_focal: p.play_id === data.focal_play_id,
  }));

  // Animation: progressively reveal points.
  const [revealed, setRevealed] = useState(0);
  useEffect(() => {
    setRevealed(0);
    if (points.length === 0) return;
    let cancelled = false;
    let frame = 0;
    function step() {
      if (cancelled) return;
      frame += 1;
      setRevealed(Math.min(points.length, frame));
      if (frame < points.length) {
        setTimeout(step, 60);
      }
    }
    step();
    return () => {
      cancelled = true;
    };
  }, [data.focal_play_id, points.length]);

  const visible = points.slice(0, revealed);
  const focalIndex = points.findIndex((p) => p.is_focal);

  return (
    <div className="h-56 w-full">
      <ResponsiveContainer>
        <LineChart data={visible} margin={{ left: 0, right: 12, top: 8, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis
            dataKey="i"
            tick={{ fontSize: 10, fill: "#64748b" }}
            tickFormatter={(v) => {
              const p = points[v];
              return p ? `Q${p.qtr}` : "";
            }}
            interval="preserveStartEnd"
            stroke="#94a3b8"
          />
          <YAxis
            domain={[0, 1]}
            tick={{ fontSize: 10, fill: "#64748b" }}
            tickFormatter={(v) => `${Math.round(v * 100)}%`}
            stroke="#94a3b8"
          />
          <Tooltip
            content={({ active, payload }) => {
              if (!active || !payload || !payload.length) return null;
              const p = payload[0].payload;
              return (
                <div className="rounded-md border border-slate-200 bg-white p-2 text-xs shadow-sm">
                  <div className="font-medium mono">
                    Q{p.qtr} · WP {focalOffense}: {(p.wp * 100).toFixed(1)}%
                  </div>
                  <div className="text-slate-500 max-w-xs truncate">{p.desc}</div>
                </div>
              );
            }}
          />
          <ReferenceLine y={0.5} stroke="#cbd5e1" strokeDasharray="3 3" />
          <Line
            type="monotone"
            dataKey="wp"
            stroke="#0f172a"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
          {focalIndex >= 0 && focalIndex < visible.length && (
            <ReferenceDot
              x={focalIndex}
              y={points[focalIndex].wp}
              r={5}
              fill="#dc2626"
              stroke="#fff"
              strokeWidth={2}
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
