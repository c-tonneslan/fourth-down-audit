"""Feature engineering for the win-probability model + 4th-down decision models."""
from __future__ import annotations

import numpy as np
import pandas as pd

WP_FEATURES = [
    "yardline_100",
    "ydstogo",
    "down",
    "game_seconds_remaining",
    "half_seconds_remaining",
    "qtr",
    "score_differential",
    "posteam_timeouts_remaining",
    "defteam_timeouts_remaining",
    "goal_to_go",
    "is_home",
    "receive_2h_ko",
]


def _is_home(df: pd.DataFrame) -> pd.Series:
    return (df["posteam"] == df["home_team"]).astype("int8")


def _receive_2h_ko(df: pd.DataFrame) -> pd.Series:
    """Approximation: in Q3 with 14:00+ remaining, team with the ball received the kickoff.

    We don't have the explicit field; this approximation is what nflfastR does early.
    """
    q3 = df["qtr"] == 3
    near_start = df["half_seconds_remaining"] >= 1700
    return (q3 & near_start).astype("int8")


def wp_features(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["yardline_100"] = df["yardline_100"].astype("float32")
    out["ydstogo"] = df["ydstogo"].astype("float32")
    out["down"] = df["down"].astype("float32")
    out["game_seconds_remaining"] = df["game_seconds_remaining"].astype("float32")
    out["half_seconds_remaining"] = df["half_seconds_remaining"].astype("float32")
    out["qtr"] = df["qtr"].astype("float32")
    out["score_differential"] = df["score_differential"].astype("float32")
    out["posteam_timeouts_remaining"] = df["posteam_timeouts_remaining"].astype("float32")
    out["defteam_timeouts_remaining"] = df["defteam_timeouts_remaining"].astype("float32")
    out["goal_to_go"] = df["goal_to_go"].fillna(0).astype("float32")
    out["is_home"] = _is_home(df).astype("float32")
    out["receive_2h_ko"] = _receive_2h_ko(df).astype("float32")
    return out


def filter_wp_training(df: pd.DataFrame) -> pd.DataFrame:
    """Rows valid for WP model training.

    Drop kickoffs/extra points/two-point plays/timeouts/missing labels.
    """
    mask = (
        df["posteam"].notna()
        & df["down"].notna()
        & df["yardline_100"].notna()
        & df["game_seconds_remaining"].notna()
        & df["score_differential"].notna()
        & df["posteam_won"].notna()
        & (df["kickoff_attempt"].fillna(0) == 0)
        & (df["extra_point_attempt"].fillna(0) == 0)
        & (df["two_point_attempt"].fillna(0) == 0)
        & (df["timeout"].fillna(0) == 0)
    )
    return df.loc[mask].copy()


def filter_fourth_downs(df: pd.DataFrame) -> pd.DataFrame:
    """Real 4th-down decisions: down == 4, with an actual play type recorded.

    We exclude pre-snap penalties that aborted the play (no play_type) and
    end-of-half kneeldowns. The actual decision is `go`, `punt`, or `fg` based
    on what happened.
    """
    mask = (
        (df["down"] == 4)
        & df["yardline_100"].notna()
        & df["ydstogo"].notna()
        & df["game_seconds_remaining"].notna()
        & df["posteam"].notna()
        & df["play_type"].isin(["pass", "run", "punt", "field_goal"])
    )
    out = df.loc[mask].copy()
    pt = out["play_type"]
    decision = np.where(
        pt == "punt", "punt",
        np.where(pt == "field_goal", "fg", "go"),
    )
    out["actual_decision"] = decision
    out["converted"] = (out["fourth_down_converted"].fillna(0) == 1).astype("int8")
    return out


# ---- Field-goal & punt support features ----------------------------------

def fg_features(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    # FG attempts are from kick_distance ≈ yardline_100 + 17.
    out["kick_distance"] = (df["yardline_100"] + 17).astype("float32")
    return out


def conversion_features(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["yardline_100"] = df["yardline_100"].astype("float32")
    out["ydstogo"] = df["ydstogo"].astype("float32")
    # Distance buckets: short (<=2), medium (3-6), long (>=7).
    out["short"] = (df["ydstogo"] <= 2).astype("float32")
    out["medium"] = ((df["ydstogo"] >= 3) & (df["ydstogo"] <= 6)).astype("float32")
    return out
