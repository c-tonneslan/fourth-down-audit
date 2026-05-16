"""FastAPI app for the 4th-down audit."""
from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from fda.api.deps import get_conn
from fda.config import MODELS_DIR, SEASONS_SCORE

app = FastAPI(
    title="4th-Down Audit API",
    description="Win-probability-based audit of every NFL 4th-down decision.",
    version="0.1.0",
    # On Vercel multi-service the FastAPI app is mounted at /_/backend. FastAPI's
    # root_path lets the app reason about its mount point without rewriting routes.
    root_path=os.environ.get("FDA_ROOT_PATH", ""),
)

_default_origins = "http://localhost:3000,http://127.0.0.1:3000"
_origin_env = os.environ.get("FDA_CORS_ORIGINS", _default_origins)
if _origin_env == "*":
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET"],
        allow_headers=["*"],
    )
else:
    # Allow the literal origins listed plus any vercel.app preview URL.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in _origin_env.split(",") if o.strip()],
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_methods=["GET"],
        allow_headers=["*"],
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/meta")
def meta(con: duckdb.DuckDBPyConnection = Depends(get_conn)):
    wp = json.loads((MODELS_DIR / "wp_metrics.json").read_text())
    conv = json.loads((MODELS_DIR / "conversion_metrics.json").read_text())
    fg = json.loads((MODELS_DIR / "fg_metrics.json").read_text())
    punt = json.loads((MODELS_DIR / "punt_metrics.json").read_text())
    plays = con.execute("SELECT COUNT(*) FROM plays_scored").fetchone()[0]
    coaches = con.execute("SELECT COUNT(DISTINCT coach) FROM coach_career").fetchone()[0]
    return {
        "seasons": SEASONS_SCORE,
        "plays_scored": plays,
        "coaches": coaches,
        "model_metrics": {
            "wp": wp,
            "conversion": conv,
            "fg": fg,
            "punt": {k: punt[k] for k in ("punts", "overall_net_yards", "p_blocked")},
        },
    }


@app.get("/coaches")
def coaches(
    season: int | None = Query(None, ge=2018, le=2024),
    con: duckdb.DuckDBPyConnection = Depends(get_conn),
):
    """Coach leaderboard. If `season` is provided, returns coach-season rows;
    otherwise the all-seasons-combined career view."""
    if season is None:
        rows = con.execute(
            """
            SELECT coach, plays,
                   total_wp_loss, mean_wp_loss,
                   total_ci_lo, total_ci_hi,
                   mean_ci_lo, mean_ci_hi,
                   agreement_rate,
                   n_go, n_punt, n_fg,
                   rec_go, rec_punt, rec_fg
            FROM coach_career
            ORDER BY mean_wp_loss
            """
        ).fetchdf()
    else:
        rows = con.execute(
            """
            SELECT coach, team, plays,
                   total_wp_loss, mean_wp_loss,
                   total_ci_lo, total_ci_hi,
                   mean_ci_lo, mean_ci_hi,
                   agreement_rate,
                   n_go, n_punt, n_fg,
                   rec_go, rec_punt, rec_fg
            FROM coach_season WHERE season = ?
            ORDER BY total_wp_loss
            """,
            [season],
        ).fetchdf()
    return rows.to_dict(orient="records")


@app.get("/coach/{coach}")
def coach_detail(
    coach: str,
    season: int | None = Query(None, ge=2018, le=2024),
    situation: str | None = Query(None, pattern="^(red_zone|two_minute_drill|own_territory|fg_range)$"),
    decision: str | None = Query(None, pattern="^(go|punt|fg)$"),
    con: duckdb.DuckDBPyConnection = Depends(get_conn),
):
    where = ["posteam_coach = ?"]
    params: list = [coach]
    if season is not None:
        where.append("season = ?")
        params.append(season)
    if situation is not None:
        where.append(f"{situation} = 1")
    if decision is not None:
        where.append("actual_decision = ?")
        params.append(decision)

    where_sql = " AND ".join(where)
    plays = con.execute(
        f"""
        SELECT play_id, game_id, season, week, posteam, defteam,
               qtr, ydstogo, yardline_100, game_seconds_remaining,
               half_seconds_remaining, score_differential,
               posteam_score, defteam_score, posteam_timeouts_remaining,
               defteam_timeouts_remaining, goal_to_go,
               actual_decision, recommendation,
               e_wp_go, e_wp_punt, e_wp_fg,
               p_convert, p_make_fg, expected_net_punt,
               best_wp, actual_wp, wp_loss, agreed,
               red_zone, two_minute_drill, own_territory, fg_range,
               field_goal_result, fourth_down_converted, fourth_down_failed,
               yards_gained, "desc"
        FROM plays_scored
        WHERE {where_sql}
        ORDER BY wp_loss DESC
        """,
        params,
    ).fetchdf()

    summary = {
        "coach": coach,
        "plays": int(len(plays)),
        "total_wp_loss": float(plays["wp_loss"].sum()),
        "mean_wp_loss": float(plays["wp_loss"].mean()) if len(plays) else 0.0,
        "agreement_rate": float(plays["agreed"].mean()) if len(plays) else 0.0,
    }
    return {"summary": summary, "plays": plays.to_dict(orient="records")}


@app.get("/play/{play_id}")
def play_detail(
    play_id: int,
    game_id: str = Query(...),
    con: duckdb.DuckDBPyConnection = Depends(get_conn),
):
    row = con.execute(
        """
        SELECT * FROM plays_scored
        WHERE play_id = ? AND game_id = ?
        LIMIT 1
        """,
        [play_id, game_id],
    ).fetchdf()
    if row.empty:
        raise HTTPException(status_code=404, detail="play not found")
    return row.iloc[0].to_dict()


@app.get("/wp-curve")
def wp_curve(
    game_id: str = Query(...),
    play_id: int = Query(...),
    window: int = Query(8, ge=2, le=30),
    con: duckdb.DuckDBPyConnection = Depends(get_conn),
):
    """Return surrounding plays with WP for an animated curve.

    We use nflfastR's `wp` column (already on disk) for the curve to be smooth
    and consistent with the model-validation baseline. The curve covers all
    plays in the same game, with the focal play marked.
    """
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
        [game_id],
    ).fetchdf()
    if plays.empty:
        raise HTTPException(status_code=404, detail="game not found")
    plays["wp"] = plays["wp"].astype(float)
    # Anchor index of focal play.
    matches = plays.index[plays["play_id"] == play_id].tolist()
    anchor = matches[0] if matches else len(plays) // 2
    lo = max(0, anchor - window)
    hi = min(len(plays), anchor + window + 1)
    out = plays.iloc[lo:hi].copy()
    # Always report WP from the FOCAL play's offense's POV.
    focal_offense = plays.iloc[anchor]["posteam"]
    out["wp_focal"] = out.apply(
        lambda r: r["wp"] if r["posteam"] == focal_offense else 1.0 - r["wp"],
        axis=1,
    )
    return {
        "focal_play_id": int(play_id),
        "focal_offense": focal_offense,
        "plays": out[
            ["play_id", "qtr", "game_seconds_remaining", "down", "ydstogo",
             "yardline_100", "posteam", "score_differential",
             "posteam_score", "defteam_score", "wp", "wp_focal", "desc", "play_type"]
        ].to_dict(orient="records"),
    }
