"""Dump every JSON file the frontend needs into frontend/public/data/.

Layout:
  data/
    meta.json                       model metrics + season list
    coaches/
      all.json                      career leaderboard (all seasons combined)
      <season>.json                 per-season leaderboard
    plays/
      <slug>.json                   every 4th-down play for a coach (all seasons)
    game/
      <game_id>.json                surrounding pbp plays for WP curve

The frontend reads these directly. No FastAPI in production.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

from fda.config import DUCKDB_PATH

FRONTEND_DATA = Path(__file__).resolve().parents[2] / "frontend" / "public" / "data"


def _slug(name: str) -> str:
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        # Keep floats compact; the wire size matters.
        json.dump(payload, f, separators=(",", ":"), default=_default)


def _default(o):
    # Coerce numpy/pandas scalars to native types.
    if hasattr(o, "item"):
        return o.item()
    if isinstance(o, (pd.Timestamp,)):
        return o.isoformat()
    raise TypeError(f"unserializable: {type(o)}")


def _nan_to_none(records: list[dict]) -> list[dict]:
    """Replace NaN floats with None so the JSON is parseable."""
    import math

    for r in records:
        for k, v in list(r.items()):
            if isinstance(v, float) and math.isnan(v):
                r[k] = None
    return records


def main() -> int:
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    FRONTEND_DATA.mkdir(parents=True, exist_ok=True)

    # ---- meta.json -------------------------------------------------------
    metrics = {
        "wp": json.loads(
            (Path(__file__).resolve().parents[1] / "models" / "wp_metrics.json").read_text()
        ),
        "conversion": json.loads(
            (Path(__file__).resolve().parents[1] / "models" / "conversion_metrics.json").read_text()
        ),
        "fg": json.loads(
            (Path(__file__).resolve().parents[1] / "models" / "fg_metrics.json").read_text()
        ),
        "punt": json.loads(
            (Path(__file__).resolve().parents[1] / "models" / "punt_metrics.json").read_text()
        ),
    }
    plays_count = con.execute("SELECT COUNT(*) FROM plays_scored").fetchone()[0]
    coaches_count = con.execute("SELECT COUNT(DISTINCT coach) FROM coach_career").fetchone()[0]
    seasons = sorted(
        r[0] for r in con.execute("SELECT DISTINCT season FROM plays_scored").fetchall()
    )
    _write_json(
        FRONTEND_DATA / "meta.json",
        {
            "seasons": seasons,
            "plays_scored": int(plays_count),
            "coaches": int(coaches_count),
            "model_metrics": metrics,
        },
    )

    # ---- coaches/all.json (career) --------------------------------------
    career = con.execute("SELECT * FROM coach_career ORDER BY mean_wp_loss").fetchdf()
    career["slug"] = career["coach"].map(_slug)
    _write_json(
        FRONTEND_DATA / "coaches" / "all.json",
        _nan_to_none(career.to_dict(orient="records")),
    )

    # ---- coaches/<season>.json ------------------------------------------
    for s in seasons:
        cs = con.execute(
            "SELECT * FROM coach_season WHERE season = ? ORDER BY total_wp_loss",
            [s],
        ).fetchdf()
        cs["slug"] = cs["coach"].map(_slug)
        _write_json(
            FRONTEND_DATA / "coaches" / f"{s}.json",
            _nan_to_none(cs.to_dict(orient="records")),
        )

    # ---- plays/<slug>.json (all plays for a coach across all seasons) ---
    coaches = con.execute(
        "SELECT DISTINCT posteam_coach FROM plays_scored WHERE posteam_coach IS NOT NULL"
    ).fetchdf()["posteam_coach"].tolist()

    play_cols = [
        "play_id", "game_id", "season", "week", "posteam", "defteam",
        "qtr", "ydstogo", "yardline_100", "game_seconds_remaining",
        "half_seconds_remaining", "score_differential",
        "posteam_score", "defteam_score",
        "posteam_timeouts_remaining", "defteam_timeouts_remaining",
        "goal_to_go",
        "actual_decision", "recommendation",
        "e_wp_go", "e_wp_punt", "e_wp_fg",
        "p_convert", "p_make_fg", "expected_net_punt",
        "best_wp", "actual_wp", "wp_loss", "agreed",
        "red_zone", "two_minute_drill", "own_territory", "fg_range",
        "field_goal_result", "fourth_down_converted", "fourth_down_failed",
        "yards_gained", "desc",
    ]
    col_sql = ", ".join(f'"{c}"' if c == "desc" else c for c in play_cols)

    coach_index = []
    for coach in coaches:
        df = con.execute(
            f"""
            SELECT {col_sql} FROM plays_scored
            WHERE posteam_coach = ?
            ORDER BY wp_loss DESC
            """,
            [coach],
        ).fetchdf()
        slug = _slug(coach)
        _write_json(
            FRONTEND_DATA / "plays" / f"{slug}.json",
            {
                "coach": coach,
                "slug": slug,
                "plays": _nan_to_none(df.to_dict(orient="records")),
            },
        )
        coach_index.append({"coach": coach, "slug": slug, "plays": int(len(df))})

    _write_json(FRONTEND_DATA / "coaches" / "index.json", coach_index)

    # ---- game/<game_id>.json (pbp slice for WP curves) ------------------
    games_with_4th = con.execute(
        "SELECT DISTINCT game_id FROM plays_scored"
    ).fetchdf()["game_id"].tolist()

    print(f"Writing {len(games_with_4th)} game files for WP curves...", flush=True)
    for gid in games_with_4th:
        plays = con.execute(
            """
            SELECT play_id, qtr, game_seconds_remaining, half_seconds_remaining,
                   down, ydstogo, yardline_100, posteam, defteam,
                   posteam_score, defteam_score, score_differential,
                   wp, vegas_wp, "desc", play_type
            FROM pbp
            WHERE game_id = ?
              AND posteam IS NOT NULL
              AND wp IS NOT NULL
            ORDER BY -game_seconds_remaining, play_id
            """,
            [gid],
        ).fetchdf()
        if plays.empty:
            continue
        # Strip down to the fields the curve actually needs to keep file size down.
        keep = [
            "play_id", "qtr", "game_seconds_remaining", "down", "ydstogo",
            "yardline_100", "posteam", "score_differential",
            "posteam_score", "defteam_score", "wp", "desc", "play_type",
        ]
        out = plays[[c for c in keep if c in plays.columns]]
        _write_json(
            FRONTEND_DATA / "game" / f"{gid}.json",
            _nan_to_none(out.to_dict(orient="records")),
        )

    con.close()
    print(f"Wrote static data to {FRONTEND_DATA}.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
