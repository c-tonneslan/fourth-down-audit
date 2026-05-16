"""Load raw parquet into DuckDB with a normalized schema."""
from __future__ import annotations

import duckdb
import pandas as pd

from fda.config import DUCKDB_PATH, RAW_DIR


PBP_COLUMNS = [
    "play_id",
    "game_id",
    "season",
    "season_type",
    "week",
    "home_team",
    "away_team",
    "posteam",
    "defteam",
    "posteam_type",
    "qtr",
    "down",
    "ydstogo",
    "yardline_100",
    "game_seconds_remaining",
    "half_seconds_remaining",
    "quarter_seconds_remaining",
    "score_differential",
    "posteam_score",
    "defteam_score",
    "posteam_timeouts_remaining",
    "defteam_timeouts_remaining",
    "play_type",
    "pass",
    "rush",
    "first_down",
    "fourth_down_converted",
    "fourth_down_failed",
    "field_goal_attempt",
    "field_goal_result",
    "kick_distance",
    "punt_attempt",
    "punt_blocked",
    "wp",
    "wpa",
    "vegas_wp",
    "vegas_wpa",
    "ep",
    "epa",
    "result",  # final home margin (home - away)
    "home_score",
    "away_score",
    "desc",
    "yrdln",
    "drive",
    "fixed_drive",
    "fixed_drive_result",
    "two_point_attempt",
    "extra_point_attempt",
    "kickoff_attempt",
    "timeout",
    "goal_to_go",
    "score",
    "td_team",
    "touchdown",
    "safety",
    "interception",
    "fumble_lost",
    "return_yards",
    "yards_gained",
]


def _load_one(path) -> pd.DataFrame:
    df = pd.read_parquet(path)
    keep = [c for c in PBP_COLUMNS if c in df.columns]
    df = df[keep].copy()
    return df


def _won_by_offense(df: pd.DataFrame) -> pd.Series:
    """Did the team with possession ultimately win this game?

    nflverse's `result` is home - away final margin. We map to posteam = 1 if win,
    0 if loss, 0.5 if tie (rare). NaN if game incomplete (ongoing-week edge case).
    """
    home_won = (df["result"] > 0).astype("Int8")
    away_won = (df["result"] < 0).astype("Int8")
    tie = (df["result"] == 0).astype("Int8")
    is_home = (df["posteam"] == df["home_team"])
    win = pd.Series(0.0, index=df.index, dtype="float32")
    win = win.where(~is_home, home_won.astype("float32"))
    win = win.where(is_home, away_won.astype("float32"))
    win = win.mask(tie == 1, 0.5)
    win = win.mask(df["result"].isna(), pd.NA)
    return win


def build_duckdb(seasons: list[int]) -> None:
    DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
    frames = []
    for s in seasons:
        path = RAW_DIR / f"pbp_{s}.parquet"
        if not path.exists():
            raise FileNotFoundError(f"missing {path}; run fetch first")
        df = _load_one(path)
        df["posteam_won"] = _won_by_offense(df)
        frames.append(df)
    pbp = pd.concat(frames, ignore_index=True)

    # Attach head coach per (season, team) from games metadata.
    games = pd.read_csv(RAW_DIR / "games.csv", low_memory=False)
    coach_long = pd.concat(
        [
            games[["season", "home_team", "home_coach"]].rename(
                columns={"home_team": "team", "home_coach": "coach"}
            ),
            games[["season", "away_team", "away_coach"]].rename(
                columns={"away_team": "team", "away_coach": "coach"}
            ),
        ],
        ignore_index=True,
    ).dropna(subset=["coach"])
    coach_long = (
        coach_long.groupby(["season", "team", "coach"]).size().reset_index(name="games")
    )
    # Pick the coach who coached the most games for each (season, team).
    coach_long = coach_long.sort_values(["season", "team", "games"], ascending=[True, True, False])
    primary_coach = coach_long.groupby(["season", "team"], as_index=False).first()[
        ["season", "team", "coach"]
    ]

    con = duckdb.connect(str(DUCKDB_PATH))
    con.execute("DROP TABLE IF EXISTS pbp")
    con.register("pbp_df", pbp)
    con.execute("CREATE TABLE pbp AS SELECT * FROM pbp_df")
    con.unregister("pbp_df")

    con.execute("DROP TABLE IF EXISTS coaches")
    con.register("coach_df", primary_coach)
    con.execute("CREATE TABLE coaches AS SELECT * FROM coach_df")
    con.unregister("coach_df")

    con.execute("CREATE INDEX IF NOT EXISTS idx_pbp_game ON pbp(game_id)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_pbp_season ON pbp(season)")
    con.close()
