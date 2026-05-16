"""P(make) for field-goal attempts. Logistic regression on kick distance."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss

from fda.config import MODELS_DIR

MODEL_PATH = MODELS_DIR / "fg.joblib"
METRICS_PATH = MODELS_DIR / "fg_metrics.json"


def _features(df: pd.DataFrame) -> np.ndarray:
    """Use kick_distance directly if recorded, else derive from yardline_100."""
    d = df.copy()
    kd = d["kick_distance"].where(
        d["kick_distance"].notna(), d["yardline_100"] + 17
    )
    # Two features: linear distance and squared distance (curvature).
    return np.column_stack([kd.values.astype(float), (kd.values.astype(float) ** 2)])


def train(pbp: pd.DataFrame, test_season: int) -> dict:
    fg = pbp[pbp["field_goal_attempt"].fillna(0) == 1].copy()
    fg = fg[fg["field_goal_result"].isin(["made", "missed", "blocked"])]
    fg["made"] = (fg["field_goal_result"] == "made").astype("int8")

    train_df = fg[fg["season"] != test_season]
    test_df = fg[fg["season"] == test_season]

    X_train = _features(train_df)
    y_train = train_df["made"].values
    X_test = _features(test_df)
    y_test = test_df["made"].values

    clf = LogisticRegression(C=1.0, max_iter=200)
    clf.fit(X_train, y_train)
    pred = clf.predict_proba(X_test)[:, 1]

    metrics = {
        "test_attempts": int(len(y_test)),
        "test_log_loss": float(log_loss(y_test, pred.clip(1e-6, 1 - 1e-6))),
        "test_brier": float(brier_score_loss(y_test, pred)),
        "overall_make_rate": float(fg["made"].mean()),
    }
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"clf": clf}, MODEL_PATH)
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)
    return metrics


def load():
    return joblib.load(MODEL_PATH)


def predict(model, kick_distance: np.ndarray) -> np.ndarray:
    X = np.column_stack([kick_distance.astype(float), kick_distance.astype(float) ** 2])
    return model["clf"].predict_proba(X)[:, 1]
