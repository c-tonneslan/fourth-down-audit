"""Compute counterfactual win probabilities for the three 4th-down options.

For each 4th-down play we build three synthetic post-decision game states,
score each with the WP model, then take a weighted expectation.

A note on perspective: WP is always reported from the offense's POV at the
time of the snap. After a punt or a made FG, possession changes — so the
WP of the new state from *its* posteam POV is for the opponent, and we
report (1 - that) for the kicking team.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fda.data.features import WP_FEATURES, wp_features
from fda.model import wp as wp_model
import xgboost as xgb


# ---------------------------------------------------------------------------
# Helpers to build post-state DataFrames matching wp_features input shape.
# ---------------------------------------------------------------------------

def _empty_state(n: int, template: pd.DataFrame) -> pd.DataFrame:
    """Build an n-row frame with the same columns we feed to wp_features."""
    return pd.DataFrame(
        {
            "yardline_100": np.zeros(n, dtype="float32"),
            "ydstogo": np.full(n, 10, dtype="float32"),
            "down": np.ones(n, dtype="float32"),
            "game_seconds_remaining": template["game_seconds_remaining"].astype("float32").values,
            "half_seconds_remaining": template["half_seconds_remaining"].astype("float32").values,
            "qtr": template["qtr"].astype("float32").values,
            "score_differential": np.zeros(n, dtype="float32"),
            "posteam_timeouts_remaining": np.zeros(n, dtype="float32"),
            "defteam_timeouts_remaining": np.zeros(n, dtype="float32"),
            "goal_to_go": np.zeros(n, dtype="float32"),
            "posteam": template["posteam"].values,
            "home_team": template["home_team"].values,
        }
    )


def _wp(booster: xgb.Booster, state: pd.DataFrame) -> np.ndarray:
    feats = wp_features(state).values
    d = xgb.DMatrix(feats, feature_names=WP_FEATURES)
    return booster.predict(d).astype("float32")


# ---------------------------------------------------------------------------
# Option-specific state builders.
# ---------------------------------------------------------------------------

def go_states(plays: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Synthetic post-go states.

    Success: posteam keeps ball at yardline_100 - ydstogo (1st & 10).
    Fail:    possession flips; defense gets ball at posteam's spot (yardline_100 mirrored).
    """
    n = len(plays)
    succ = _empty_state(n, plays)
    succ["yardline_100"] = np.clip(plays["yardline_100"].values - plays["ydstogo"].values, 1, 99)
    succ["ydstogo"] = np.where(succ["yardline_100"].values < 10, succ["yardline_100"].values, 10)
    succ["down"] = 1
    succ["score_differential"] = plays["score_differential"].astype("float32").values
    succ["posteam_timeouts_remaining"] = plays["posteam_timeouts_remaining"].astype("float32").values
    succ["defteam_timeouts_remaining"] = plays["defteam_timeouts_remaining"].astype("float32").values
    succ["goal_to_go"] = (succ["yardline_100"].values <= succ["ydstogo"].values).astype("float32")
    succ["posteam"] = plays["posteam"].values
    succ["home_team"] = plays["home_team"].values

    fail = _empty_state(n, plays)
    # Defense takes over at posteam's yardline (no advance from go-fail).
    fail["yardline_100"] = np.clip(100 - plays["yardline_100"].values, 1, 99)
    fail["ydstogo"] = np.where(fail["yardline_100"].values < 10, fail["yardline_100"].values, 10)
    fail["score_differential"] = -plays["score_differential"].astype("float32").values
    fail["posteam_timeouts_remaining"] = plays["defteam_timeouts_remaining"].astype("float32").values
    fail["defteam_timeouts_remaining"] = plays["posteam_timeouts_remaining"].astype("float32").values
    fail["goal_to_go"] = (fail["yardline_100"].values <= fail["ydstogo"].values).astype("float32")
    # Flip posteam to the previous defteam.
    fail["posteam"] = plays["defteam"].values
    fail["home_team"] = plays["home_team"].values
    return succ, fail


def punt_state(plays: pd.DataFrame, expected_net: np.ndarray) -> pd.DataFrame:
    """Defense receives the punt. Their yardline_100 is what's left of the field
    after the net distance. Touchback to the 20."""
    n = len(plays)
    state = _empty_state(n, plays)
    # post-punt: receiving team at 100 - (offense_yardline - net) yardline_100.
    # offense's yardline_100 is yards from posteam's goal to opposing endzone.
    # Field-position math: punt from yardline_100 = Y, advances ball Y - net yards
    # downfield (toward opponent's endzone). Receiving team starts where the ball ends,
    # which is at field position (100 - (Y - net)) from their own goal line, i.e.,
    # their yardline_100 = 100 - (Y - net) = 100 - Y + net.
    rec_yardline = 100 - plays["yardline_100"].values + expected_net
    rec_yardline = np.clip(rec_yardline, 20, 99)  # touchback floor
    state["yardline_100"] = rec_yardline
    state["ydstogo"] = np.where(rec_yardline < 10, rec_yardline, 10)
    state["goal_to_go"] = (rec_yardline <= state["ydstogo"].values).astype("float32")
    state["score_differential"] = -plays["score_differential"].astype("float32").values
    state["posteam_timeouts_remaining"] = plays["defteam_timeouts_remaining"].astype("float32").values
    state["defteam_timeouts_remaining"] = plays["posteam_timeouts_remaining"].astype("float32").values
    state["posteam"] = plays["defteam"].values
    state["home_team"] = plays["home_team"].values
    return state


def fg_states(plays: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Post-make: opponent receives kickoff at their 25 (75 yardline_100 from their POV);
    score_diff updated.
    Post-miss: defense takes over at the spot of the kick (~yardline_100 + 7).
    """
    n = len(plays)
    yl = plays["yardline_100"].astype("float32").values

    make = _empty_state(n, plays)
    make["yardline_100"] = np.full(n, 75, dtype="float32")  # opponent at own 25
    make["ydstogo"] = 10
    make["score_differential"] = -(plays["score_differential"].astype("float32").values + 3)
    make["posteam_timeouts_remaining"] = plays["defteam_timeouts_remaining"].astype("float32").values
    make["defteam_timeouts_remaining"] = plays["posteam_timeouts_remaining"].astype("float32").values
    make["posteam"] = plays["defteam"].values
    make["home_team"] = plays["home_team"].values

    miss = _empty_state(n, plays)
    # A missed FG hands the defense the ball at the spot of the kick, which
    # is ~7 yards behind the line of scrimmage. "Behind" means further from
    # the opponent's goal, so the kick spot's offense-side yardline is
    # yl + 7 and the defense's yardline_100 is 100 - (yl + 7). Floor at 80
    # so the defense never starts worse than their own 20.
    miss_yl = np.minimum(100 - yl - 7, 80)
    miss_yl = np.clip(miss_yl, 1, 99)
    miss["yardline_100"] = miss_yl
    miss["ydstogo"] = np.where(miss_yl < 10, miss_yl, 10)
    miss["goal_to_go"] = (miss_yl <= miss["ydstogo"].values).astype("float32")
    miss["score_differential"] = -plays["score_differential"].astype("float32").values
    miss["posteam_timeouts_remaining"] = plays["defteam_timeouts_remaining"].astype("float32").values
    miss["defteam_timeouts_remaining"] = plays["posteam_timeouts_remaining"].astype("float32").values
    miss["posteam"] = plays["defteam"].values
    miss["home_team"] = plays["home_team"].values
    return make, miss


# ---------------------------------------------------------------------------
# Top-level scorer
# ---------------------------------------------------------------------------

def score_plays(
    plays: pd.DataFrame,
    booster: xgb.Booster,
    conv_model,
    fg_model,
    punt_model,
) -> pd.DataFrame:
    """Annotate each 4th-down play with E[WP] under each decision."""
    from fda.model import conversion as conv_mod
    from fda.model import fg as fg_mod
    from fda.model import punt as punt_mod

    plays = plays.reset_index(drop=True).copy()

    # P(convert), P(make FG), expected punt net.
    p_convert = conv_mod.predict(conv_model, plays)
    kick_dist = (plays["yardline_100"].astype(float) + 17).clip(17, 70).values
    # Cap FG at sane distance; the support model can't be trusted for 80-yard kicks.
    p_make_fg = fg_mod.predict(fg_model, kick_dist)
    # No coach attempts a 65+ FG; tiny make rate, treat as 0.
    p_make_fg = np.where(kick_dist > 65, 0.0, p_make_fg)
    net_punt = punt_mod.expected_net(punt_model, plays["yardline_100"].values)

    # Build counterfactual states.
    go_succ, go_fail = go_states(plays)
    fg_make, fg_miss = fg_states(plays)
    pnt = punt_state(plays, net_punt)

    # WP from the NEW posteam's perspective (post-state).
    wp_go_succ = _wp(booster, go_succ)
    wp_go_fail = _wp(booster, go_fail)        # defense's WP
    wp_fg_make = _wp(booster, fg_make)        # opponent's WP after kickoff
    wp_fg_miss = _wp(booster, fg_miss)        # opponent's WP after miss
    wp_pnt = _wp(booster, pnt)                # opponent's WP after receiving punt

    # Convert defense-perspective WPs back to offense perspective via 1 - x.
    e_go = p_convert * wp_go_succ + (1 - p_convert) * (1 - wp_go_fail)
    e_fg = p_make_fg * (1 - wp_fg_make) + (1 - p_make_fg) * (1 - wp_fg_miss)
    e_pnt = 1 - wp_pnt

    options = np.column_stack([e_go, e_pnt, e_fg])  # 0:go, 1:punt, 2:fg
    best_idx = np.argmax(options, axis=1)
    best_wp = options[np.arange(len(options)), best_idx]

    decision_names = np.array(["go", "punt", "fg"])
    rec = decision_names[best_idx]

    actual_idx = np.where(
        plays["actual_decision"].values == "go", 0,
        np.where(plays["actual_decision"].values == "punt", 1, 2),
    )
    actual_wp = options[np.arange(len(options)), actual_idx]
    wp_loss = best_wp - actual_wp  # always >= 0

    plays["e_wp_go"] = e_go.astype("float32")
    plays["e_wp_punt"] = e_pnt.astype("float32")
    plays["e_wp_fg"] = e_fg.astype("float32")
    plays["p_convert"] = p_convert.astype("float32")
    plays["p_make_fg"] = p_make_fg.astype("float32")
    plays["expected_net_punt"] = net_punt.astype("float32")
    plays["recommendation"] = rec
    plays["best_wp"] = best_wp.astype("float32")
    plays["actual_wp"] = actual_wp.astype("float32")
    plays["wp_loss"] = wp_loss.astype("float32")
    plays["agreed"] = (rec == plays["actual_decision"].values).astype("int8")
    return plays
