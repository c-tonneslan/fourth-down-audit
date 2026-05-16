export function fmtWp(n: number): string {
  return (n * 100).toFixed(1) + "%";
}

export function fmtWpDelta(n: number): string {
  const sign = n >= 0 ? "+" : "";
  return `${sign}${(n * 100).toFixed(1)}pp`;
}

export function fmtClock(gameSecsRemaining: number): string {
  // Show MM:SS remaining in the current quarter. Quarter length = 900s.
  const elapsed = 3600 - gameSecsRemaining;
  const inQuarter = elapsed % 900;
  const left = Math.max(0, 900 - inQuarter);
  const m = Math.floor(left / 60);
  const s = Math.floor(left % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function fmtFieldPos(yardline100: number, posteam: string, defteam: string): string {
  if (yardline100 === 50) return "MIDFIELD";
  if (yardline100 < 50) return `${defteam} ${yardline100}`;
  return `${posteam} ${100 - yardline100}`;
}

export function fmtDecision(d: string): string {
  if (d === "go") return "Go for it";
  if (d === "punt") return "Punt";
  if (d === "fg") return "Field goal";
  return d;
}

export function fmtSituation(p: {
  qtr: number;
  game_seconds_remaining: number;
  ydstogo: number;
  yardline_100: number;
  posteam: string;
  defteam: string;
  score_differential: number;
}): string {
  return `Q${p.qtr} ${fmtClock(p.game_seconds_remaining)} · 4th & ${p.ydstogo} · ${fmtFieldPos(p.yardline_100, p.posteam, p.defteam)} · ${p.score_differential > 0 ? "+" : ""}${p.score_differential}`;
}
