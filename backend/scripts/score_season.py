"""Score every 4th-down play in 2018-2024 with our model, write to DuckDB.

Also computes per-coach-season aggregates with bootstrap confidence intervals
and writes those to a separate table for the API.
"""
from __future__ import annotations

import sys

import duckdb
import pandas as pd

from fda.config import DUCKDB_PATH, SEASONS_SCORE
from fda.data.features import filter_fourth_downs
from fda.decision.ci import bootstrap_coach_totals
from fda.decision.score import score_plays
from fda.model import conversion as conv_mod
from fda.model import fg as fg_mod
from fda.model import punt as punt_mod
from fda.model import wp as wp_mod


def _situation_flags(df: pd.DataFrame) -> pd.DataFrame:
    df["red_zone"] = (df["yardline_100"] <= 20).astype("int8")
    df["two_minute_drill"] = (
        ((df["qtr"] == 2) & (df["half_seconds_remaining"] <= 120))
        | ((df["qtr"] == 4) & (df["game_seconds_remaining"] <= 120))
    ).astype("int8")
    df["own_territory"] = (df["yardline_100"] >= 50).astype("int8")
    df["fg_range"] = (df["yardline_100"] <= 35).astype("int8")  # ~52 yd FG or shorter
    return df


def main() -> int:
    con = duckdb.connect(str(DUCKDB_PATH))
    pbp = con.execute(
        f"SELECT * FROM pbp WHERE season IN ({','.join(str(s) for s in SEASONS_SCORE)})"
    ).fetchdf()
    coaches = con.execute("SELECT * FROM coaches").fetchdf()
    print(f"Loaded {len(pbp):,} plays.", flush=True)

    booster = wp_mod.load()
    conv = conv_mod.load()
    fg = fg_mod.load()
    punt = punt_mod.load()

    plays = filter_fourth_downs(pbp)
    plays = plays.merge(
        coaches.rename(columns={"team": "posteam"}),
        on=["season", "posteam"],
        how="left",
    ).rename(columns={"coach": "posteam_coach"})
    print(f"Filtered to {len(plays):,} 4th-down decisions.", flush=True)

    scored = score_plays(plays, booster, conv, fg, punt)
    scored = _situation_flags(scored)

    # Persist the per-play scored table.
    keep = [
        "play_id", "game_id", "season", "season_type", "week",
        "home_team", "away_team", "posteam", "defteam", "posteam_coach",
        "qtr", "down", "ydstogo", "yardline_100", "yrdln",
        "game_seconds_remaining", "half_seconds_remaining",
        "score_differential", "posteam_score", "defteam_score",
        "posteam_timeouts_remaining", "defteam_timeouts_remaining",
        "goal_to_go", "play_type", "actual_decision", "converted",
        "fourth_down_converted", "fourth_down_failed",
        "field_goal_result", "kick_distance", "yards_gained", "desc",
        "e_wp_go", "e_wp_punt", "e_wp_fg", "p_convert", "p_make_fg",
        "expected_net_punt", "recommendation", "best_wp", "actual_wp", "wp_loss", "agreed",
        "red_zone", "two_minute_drill", "own_territory", "fg_range",
        "wp", "vegas_wp",  # nflfastR WP for plotting
    ]
    out = scored[[c for c in keep if c in scored.columns]].copy()
    con.execute("DROP TABLE IF EXISTS plays_scored")
    con.register("scored_df", out)
    con.execute("CREATE TABLE plays_scored AS SELECT * FROM scored_df")
    con.unregister("scored_df")
    con.execute("CREATE INDEX IF NOT EXISTS idx_ps_coach ON plays_scored(posteam_coach)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_ps_season ON plays_scored(season)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_ps_game ON plays_scored(game_id)")

    # Per-coach-season aggregates with bootstrap CIs.
    agg = bootstrap_coach_totals(
        scored[scored["posteam_coach"].notna()],
        by=["posteam_coach", "season"],
        n_iter=1500,
    )
    agg = agg.rename(columns={"posteam_coach": "coach"})
    # Join team for display.
    coach_team = (
        scored.dropna(subset=["posteam_coach"])
        .groupby(["posteam_coach", "season"], as_index=False)
        .agg(team=("posteam", lambda s: s.value_counts().index[0]))
        .rename(columns={"posteam_coach": "coach"})
    )
    agg = agg.merge(coach_team, on=["coach", "season"], how="left")

    con.execute("DROP TABLE IF EXISTS coach_season")
    con.register("agg_df", agg)
    con.execute("CREATE TABLE coach_season AS SELECT * FROM agg_df")
    con.unregister("agg_df")

    # Career (all seasons combined) per coach.
    career = bootstrap_coach_totals(
        scored[scored["posteam_coach"].notna()],
        by=["posteam_coach"],
        n_iter=1500,
    ).rename(columns={"posteam_coach": "coach"})
    con.execute("DROP TABLE IF EXISTS coach_career")
    con.register("career_df", career)
    con.execute("CREATE TABLE coach_career AS SELECT * FROM career_df")
    con.unregister("career_df")

    n_plays = con.execute("SELECT COUNT(*) FROM plays_scored").fetchone()[0]
    n_coaches = con.execute("SELECT COUNT(*) FROM coach_career").fetchone()[0]
    con.close()
    print(f"Wrote {n_plays:,} scored plays, {n_coaches} coach careers.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
