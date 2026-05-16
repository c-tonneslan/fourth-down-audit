"""Win-probability model. XGBoost binary classifier on game state.

Labels are `posteam_won` (1 = team with the ball won the game, 0 = lost,
0.5 = tied — we drop ties for training).
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
import xgboost as xgb

from fda.config import MODELS_DIR
from fda.data.features import WP_FEATURES, filter_wp_training, wp_features

MODEL_PATH = MODELS_DIR / "wp_xgb.json"
METRICS_PATH = MODELS_DIR / "wp_metrics.json"

PARAMS = {
    "objective": "binary:logistic",
    "eval_metric": "logloss",
    "max_depth": 6,
    "learning_rate": 0.08,
    "subsample": 0.85,
    "colsample_bytree": 0.85,
    "min_child_weight": 10,
    "tree_method": "hist",
}
NUM_BOOST_ROUND = 600
EARLY_STOPPING = 30


def train(pbp: pd.DataFrame, test_season: int) -> dict:
    train_df = filter_wp_training(pbp[pbp["season"] != test_season])
    test_df = filter_wp_training(pbp[pbp["season"] == test_season])
    # Drop ties for label cleanliness.
    train_df = train_df[train_df["posteam_won"] != 0.5]
    test_df = test_df[test_df["posteam_won"] != 0.5]

    X_train = wp_features(train_df).values
    y_train = train_df["posteam_won"].astype("int8").values
    X_test = wp_features(test_df).values
    y_test = test_df["posteam_won"].astype("int8").values

    # Group by game so we don't leak game state across folds (here we just
    # hold out a season, but for the eval split we sample 10% of train games
    # for early stopping).
    rng = np.random.default_rng(7)
    games = train_df["game_id"].unique()
    val_games = rng.choice(games, size=int(0.10 * len(games)), replace=False)
    val_mask = train_df["game_id"].isin(val_games).values

    dtrain = xgb.DMatrix(X_train[~val_mask], label=y_train[~val_mask], feature_names=WP_FEATURES)
    dval = xgb.DMatrix(X_train[val_mask], label=y_train[val_mask], feature_names=WP_FEATURES)
    dtest = xgb.DMatrix(X_test, label=y_test, feature_names=WP_FEATURES)

    booster = xgb.train(
        PARAMS,
        dtrain,
        num_boost_round=NUM_BOOST_ROUND,
        evals=[(dtrain, "train"), (dval, "val")],
        early_stopping_rounds=EARLY_STOPPING,
        verbose_eval=50,
    )

    pred = booster.predict(dtest, iteration_range=(0, booster.best_iteration + 1))
    metrics = {
        "test_season": int(test_season),
        "test_plays": int(len(y_test)),
        "log_loss": float(log_loss(y_test, pred)),
        "brier": float(brier_score_loss(y_test, pred)),
        "auc": float(roc_auc_score(y_test, pred)),
        "best_iteration": int(booster.best_iteration),
    }

    # Compare against nflfastR's bundled WP when available.
    if "wp" in test_df.columns and test_df["wp"].notna().any():
        nfl_pred = test_df["wp"].astype(float)
        valid = nfl_pred.notna().values
        if valid.sum() > 1000:
            metrics["nflfastR_log_loss"] = float(
                log_loss(y_test[valid], nfl_pred[valid].clip(1e-6, 1 - 1e-6))
            )
            metrics["nflfastR_brier"] = float(
                brier_score_loss(y_test[valid], nfl_pred[valid])
            )

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    booster.save_model(str(MODEL_PATH))
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)
    return metrics


def load() -> xgb.Booster:
    booster = xgb.Booster()
    booster.load_model(str(MODEL_PATH))
    return booster


def predict(booster: xgb.Booster, df: pd.DataFrame) -> np.ndarray:
    """Return P(posteam wins) per row of df."""
    feats = wp_features(df)
    d = xgb.DMatrix(feats.values, feature_names=WP_FEATURES)
    return booster.predict(d)
