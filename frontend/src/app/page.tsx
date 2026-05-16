import { Suspense } from "react";
import { Leaderboard } from "@/components/Leaderboard";
import { SeasonFilter } from "@/components/SeasonFilter";
import { apiGet } from "@/lib/api";
import { CoachRow, Meta } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function Home({
  searchParams,
}: {
  searchParams: Promise<{ season?: string }>;
}) {
  const sp = await searchParams;
  const season = sp.season ? parseInt(sp.season, 10) : null;
  const path = season ? `/coaches?season=${season}` : "/coaches";

  let rows: CoachRow[] = [];
  let meta: Meta | null = null;
  let errorMsg: string | null = null;
  try {
    [rows, meta] = await Promise.all([
      apiGet<CoachRow[]>(path),
      apiGet<Meta>("/meta"),
    ]);
  } catch (e) {
    errorMsg = e instanceof Error ? e.message : "unknown error";
  }

  const m = meta?.model_metrics.wp;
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
        {meta && (
          <p className="text-xs text-slate-500 mono">
            {meta.plays_scored.toLocaleString()} scored plays · {meta.coaches} coaches ·
            WP model log-loss {m?.log_loss.toFixed(3)} (nflfastR: {m?.nflfastR_log_loss?.toFixed(3) ?? "n/a"})
          </p>
        )}
      </section>

      <Suspense>
        <SeasonFilter active={season} />
      </Suspense>

      {errorMsg ? (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          API unreachable: <span className="mono">{errorMsg}</span>
          <p className="mt-1 text-amber-700">
            Start it with <span className="mono">uvicorn fda.api.main:app --port 8001</span> in the backend folder.
          </p>
        </div>
      ) : (
        <Leaderboard rows={rows} season={season} />
      )}
    </div>
  );
}
