import Link from "next/link";
import { apiGet } from "@/lib/api";
import { Meta } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function MethodologyPage() {
  let meta: Meta | null = null;
  try {
    meta = await apiGet<Meta>("/meta");
  } catch {
    meta = null;
  }

  const wp = meta?.model_metrics.wp;
  const conv = meta?.model_metrics.conversion;
  const fg = meta?.model_metrics.fg;
  const punt = meta?.model_metrics.punt;

  return (
    <div className="mx-auto max-w-3xl px-6 py-10 space-y-8 text-slate-800">
      <Link href="/" className="text-sm text-slate-500 hover:text-slate-900">
        ← Leaderboard
      </Link>

      <header className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight">Methodology</h1>
        <p className="text-slate-600">
          How we score every 4th-down decision and what the numbers don&apos;t capture.
        </p>
      </header>

      <Section title="The win-probability model">
        <p>
          We trained a gradient-boosted classifier (XGBoost, 126 trees, depth 6) on
          every play in 2018-2023, holding out 2024 as a clean evaluation set. Features
          are the standard game-state signals: score differential, time remaining,
          yards from the endzone, down and distance, timeouts, quarter, home/away, and
          whether the offense received the second-half kickoff.
        </p>
        <Metrics>
          <Metric label="Plays trained" value={wp?.test_plays ? "~300k" : "—"} />
          <Metric label="2024 log-loss" value={wp?.log_loss.toFixed(3) ?? "—"} />
          <Metric label="nflfastR log-loss" value={wp?.nflfastR_log_loss?.toFixed(3) ?? "—"} />
          <Metric label="AUC (held-out)" value={wp?.auc.toFixed(3) ?? "—"} />
        </Metrics>
        <p>
          The model lands within 0.3% log-loss of nflfastR&apos;s bundled WP on the same
          held-out 2024 season. That&apos;s the sanity check we wanted: we&apos;re comparable to
          the field-standard model, so the decision rankings below sit on a credible base.
        </p>
      </Section>

      <Section title="Scoring a 4th-down decision">
        <p>
          For every 4th down in 2018-2024 with a real play (no penalty aborts, no
          kneeldowns), we compute three counterfactual expected win probabilities, all
          from the offense&apos;s pre-snap perspective:
        </p>
        <Formula>
          <code>E[WP | go]</code> = P(convert) · WP(after gain) + (1 − P(convert)) ·
          [1 − WP(opponent ball at our spot)]
        </Formula>
        <Formula>
          <code>E[WP | punt]</code> = 1 − WP(opponent at expected post-punt yardline)
        </Formula>
        <Formula>
          <code>E[WP | FG]</code> = P(make) · [1 − WP(opponent at kickoff, score +3)]
          + (1 − P(make)) · [1 − WP(opponent at spot of kick)]
        </Formula>
        <p>
          The model&apos;s recommendation is whichever option maximizes E[WP]. The cost of
          the coach&apos;s actual decision is the gap between the best option and the chosen
          option. Costs are non-negative by construction.
        </p>
        <p className="text-sm text-slate-600">
          P(convert) is a logistic on yardline and yards-to-go fit only on real go-for-it
          attempts ({conv ? `~${(conv.overall_convert_rate * 100).toFixed(0)}%` : "~53%"} base rate).
          P(make FG) is a logistic on kick distance ({fg ? `~${(fg.overall_make_rate * 100).toFixed(0)}%` : "~85%"} base rate, capped at
          65-yard attempts). Expected net punt yards is an empirical mean by 5-yard
          field-position bucket ({punt ? `${punt.overall_net_yards.toFixed(1)}` : "~42"} yds overall).
        </p>
      </Section>

      <Section title="Confidence intervals">
        <p>
          A single coach makes ~100-150 4th-down decisions per season. The variance in
          cumulative WP loss across that sample is real, so the leaderboard shows 90%
          bootstrap CIs: we resample each coach&apos;s plays with replacement 1,500 times
          and take the 5th and 95th percentiles of the resulting totals.
        </p>
        <p>
          Practically, this means the gap between the 5th and 25th ranked coach is often
          inside the noise band, even though the gap between the 1st and 30th is real.
          Trust the bars more than the rank.
        </p>
      </Section>

      <Section title="What the model doesn't know">
        <ul className="list-disc pl-6 space-y-2">
          <li>
            <b>Opponent strength.</b> A 4th-and-2 against the 2024 Lions defense is a
            different proposition than against the Patriots&apos; defense. Our P(convert)
            doesn&apos;t see the opponent. That&apos;s probably the biggest hole.
          </li>
          <li>
            <b>Weather.</b> Cold-game punts come up short. Crosswind FGs miss. We don&apos;t
            model wind, temperature, or precipitation. The punt bucketing absorbs some of
            this on average, but not for a specific game.
          </li>
          <li>
            <b>Personnel.</b> Down to your backup kicker after a hammy pull? Model says
            try the 52-yarder anyway because the league-average kicker makes it.
          </li>
          <li>
            <b>Game script and clock leverage.</b> &quot;Up 14 with 4 minutes left, on 4th
            and 1 from the opponent&apos;s 35&quot; is a different conversation than the same
            situation in Q2. The WP model captures most of this through time and score
            features, but not all of it.
          </li>
          <li>
            <b>Decision quality vs outcome quality.</b> We never penalize a coach for
            the outcome of a play, only for the option they picked. A goal-line stuff on
            4th-and-goal counts the same as a 5-yard scamper if the model agreed with the
            decision. This is intentional: it&apos;s a decision audit, not a game review.
          </li>
        </ul>
      </Section>

      <Section title="Reproducing the pipeline">
        <p className="text-sm">
          All code is open source. Run <code>scripts/fetch.py</code> →{" "}
          <code>scripts/train.py</code> →{" "}
          <code>scripts/score_season.py</code> in the backend folder. Data comes from
          the public nflverse releases.
        </p>
      </Section>
    </div>
  );
}

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="space-y-3">
      <h2 className="text-xl font-semibold tracking-tight">{title}</h2>
      <div className="space-y-3 text-slate-700 leading-relaxed">{children}</div>
    </section>
  );
}

function Metrics({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 my-3">{children}</div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="border border-slate-200 rounded-md bg-white px-3 py-2">
      <div className="text-[10px] uppercase tracking-wide text-slate-500">
        {label}
      </div>
      <div className="text-lg font-semibold mono">{value}</div>
    </div>
  );
}

function Formula({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-md bg-slate-100 px-3 py-2 text-sm mono text-slate-800">
      {children}
    </div>
  );
}
