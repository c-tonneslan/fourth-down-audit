"use client";

import { useRouter, useSearchParams, usePathname } from "next/navigation";

const SEASONS = [2024, 2023, 2022, 2021, 2020, 2019, 2018];

export function SeasonFilter() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const seasonParam = params.get("season");
  const active = seasonParam ? parseInt(seasonParam, 10) : null;

  function set(season: number | null) {
    const sp = new URLSearchParams(params.toString());
    if (season === null) sp.delete("season");
    else sp.set("season", String(season));
    const qs = sp.toString();
    router.push(qs ? `${pathname}?${qs}` : pathname);
  }

  return (
    <div className="flex flex-wrap gap-2">
      <button
        onClick={() => set(null)}
        className={`px-3 py-1 rounded-full text-sm border transition ${
          active === null
            ? "bg-slate-900 text-white border-slate-900"
            : "bg-white text-slate-700 border-slate-200 hover:border-slate-400"
        }`}
      >
        All-time
      </button>
      {SEASONS.map((s) => (
        <button
          key={s}
          onClick={() => set(s)}
          className={`px-3 py-1 rounded-full text-sm border transition ${
            active === s
              ? "bg-slate-900 text-white border-slate-900"
              : "bg-white text-slate-700 border-slate-200 hover:border-slate-400"
          }`}
        >
          {s}
        </button>
      ))}
    </div>
  );
}
