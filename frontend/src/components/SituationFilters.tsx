"use client";

import { useRouter, useSearchParams, usePathname } from "next/navigation";

const SITUATIONS = [
  { key: "red_zone", label: "Red zone" },
  { key: "two_minute_drill", label: "Two-minute" },
  { key: "own_territory", label: "Own territory" },
  { key: "fg_range", label: "FG range" },
];

const DECISIONS = [
  { key: "go", label: "Went for it" },
  { key: "punt", label: "Punted" },
  { key: "fg", label: "Kicked FG" },
];

export function SituationFilters() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const situation = params.get("situation");
  const decision = params.get("decision");

  function setParam(key: string, value: string | null) {
    const sp = new URLSearchParams(params.toString());
    if (value === null) sp.delete(key);
    else sp.set(key, value);
    const qs = sp.toString();
    router.push(qs ? `${pathname}?${qs}` : pathname);
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-slate-500 mr-2 uppercase tracking-wide">
          Situation
        </span>
        <Pill active={situation === null} onClick={() => setParam("situation", null)}>
          Any
        </Pill>
        {SITUATIONS.map((s) => (
          <Pill
            key={s.key}
            active={situation === s.key}
            onClick={() => setParam("situation", s.key)}
          >
            {s.label}
          </Pill>
        ))}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-slate-500 mr-2 uppercase tracking-wide">
          Decision
        </span>
        <Pill active={decision === null} onClick={() => setParam("decision", null)}>
          Any
        </Pill>
        {DECISIONS.map((d) => (
          <Pill
            key={d.key}
            active={decision === d.key}
            onClick={() => setParam("decision", d.key)}
          >
            {d.label}
          </Pill>
        ))}
      </div>
    </div>
  );
}

function Pill({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      onClick={onClick}
      className={`px-3 py-1 rounded-full text-xs border transition ${
        active
          ? "bg-slate-900 text-white border-slate-900"
          : "bg-white text-slate-700 border-slate-200 hover:border-slate-400"
      }`}
    >
      {children}
    </button>
  );
}
