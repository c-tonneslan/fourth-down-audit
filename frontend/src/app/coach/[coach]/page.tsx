import Link from "next/link";
import { Suspense } from "react";
import { notFound } from "next/navigation";
import { CoachDetailView } from "@/components/CoachDetailView";
import { SeasonFilter } from "@/components/SeasonFilter";
import { SituationFilters } from "@/components/SituationFilters";
import { loadCoachIndex, loadCoachPlays } from "@/lib/api";

interface PageProps {
  params: Promise<{ coach: string }>;
}

export async function generateStaticParams() {
  const index = await loadCoachIndex();
  return index.map((c) => ({ coach: c.slug }));
}

export default async function CoachPage({ params }: PageProps) {
  const { coach: slug } = await params;
  const data = await loadCoachPlays(slug);
  if (!data) return notFound();

  return (
    <div className="mx-auto max-w-6xl px-6 py-10 space-y-6">
      <div className="flex items-center gap-2 text-sm text-slate-500">
        <Link href="/" className="hover:text-slate-900">
          ← Leaderboard
        </Link>
      </div>

      <header className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight">{data.coach}</h1>
        <p className="text-slate-600 text-sm">
          <span className="mono">{data.plays.length}</span> 4th-down decisions across {
            new Set(data.plays.map((p) => p.season)).size
          } seasons. Filter to narrow the view.
        </p>
      </header>

      <Suspense fallback={null}>
        <SeasonFilter />
      </Suspense>
      <Suspense fallback={null}>
        <SituationFilters />
      </Suspense>

      <Suspense fallback={<p className="text-slate-400 text-sm mono">loading…</p>}>
        <CoachDetailView plays={data.plays} />
      </Suspense>
    </div>
  );
}
