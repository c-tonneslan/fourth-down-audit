import { Suspense } from "react";
import { Leaderboard } from "@/components/Leaderboard";
import { SeasonFilter } from "@/components/SeasonFilter";
import { loadMeta } from "@/lib/api";

export default async function Home() {
  const meta = await loadMeta();
  const m = meta.model_metrics.wp;

  return (
    <div className="mx-auto max-w-6xl px-6 py-10 space-y-8">
      <section className="space-y-3">
        <h1 className="text-3xl font-semibold tracking-tight">
          Coach 4th-down decision quality
        </h1>
        <p className="text-slate-600 max-w-2xl">
          Every 4th-down decision in the NFL since 2018, scored against a win-probability
          model. Coaches ranked by total WP lost to the analytically optimal choice.
          Bars show 90% bootstrap confidence intervals across each coach&apos;s 4th-down sample.
        </p>
        <p className="text-xs text-slate-500 mono">
          {meta.plays_scored.toLocaleString()} scored plays · {meta.coaches} coaches ·
          WP model log-loss {m.log_loss.toFixed(3)}
          {m.nflfastR_log_loss ? ` (nflfastR: ${m.nflfastR_log_loss.toFixed(3)})` : ""}
        </p>
      </section>

      <Suspense fallback={null}>
        <SeasonFilter />
      </Suspense>

      <Suspense fallback={<p className="text-slate-400 text-sm mono">loading…</p>}>
        <Leaderboard />
      </Suspense>
    </div>
  );
}
