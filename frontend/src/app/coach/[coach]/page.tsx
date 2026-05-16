import Link from "next/link";
import { Suspense } from "react";
import { PlayList } from "@/components/PlayList";
import { SeasonFilter } from "@/components/SeasonFilter";
import { SituationFilters } from "@/components/SituationFilters";
import { apiGet } from "@/lib/api";
import { CoachDetail } from "@/lib/types";

export const dynamic = "force-dynamic";

interface PageProps {
  params: Promise<{ coach: string }>;
  searchParams: Promise<{
    season?: string;
    situation?: string;
    decision?: string;
  }>;
}

export default async function CoachPage({ params, searchParams }: PageProps) {
  const { coach: encodedCoach } = await params;
  const coach = decodeURIComponent(encodedCoach);
  const sp = await searchParams;
  const season = sp.season ?? null;
  const situation = sp.situation ?? null;
  const decision = sp.decision ?? null;

  const qs = new URLSearchParams();
  if (season) qs.set("season", season);
  if (situation) qs.set("situation", situation);
  if (decision) qs.set("decision", decision);
  const qsStr = qs.toString();
  const path = `/coach/${encodeURIComponent(coach)}${qsStr ? `?${qsStr}` : ""}`;

  let detail: CoachDetail | null = null;
  let err: string | null = null;
  try {
    detail = await apiGet<CoachDetail>(path);
  } catch (e) {
    err = e instanceof Error ? e.message : "unknown error";
  }

  return (
    <div className="mx-auto max-w-6xl px-6 py-10 space-y-6">
      <div className="flex items-center gap-2 text-sm text-slate-500">
        <Link href="/" className="hover:text-slate-900">
          ← Leaderboard
        </Link>
      </div>

      <header className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight">{coach}</h1>
        {detail && (
          <p className="text-slate-600 text-sm">
            <span className="mono">{detail.summary.plays}</span> 4th-down decisions ·
            total WP lost <span className="mono">{detail.summary.total_wp_loss.toFixed(2)}</span> ·
            agreement <span className="mono">{(detail.summary.agreement_rate * 100).toFixed(0)}%</span>
          </p>
        )}
      </header>

      <Suspense>
        <SeasonFilter active={season ? parseInt(season, 10) : null} />
      </Suspense>
      <Suspense>
        <SituationFilters situation={situation} decision={decision} />
      </Suspense>

      {err ? (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          API unreachable: <span className="mono">{err}</span>
        </div>
      ) : detail ? (
        detail.plays.length ? (
          <PlayList plays={detail.plays} />
        ) : (
          <p className="text-sm text-slate-500">No plays matched these filters.</p>
        )
      ) : null}
    </div>
  );
}
