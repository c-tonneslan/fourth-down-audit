"""P(convert) for 4th-down go-for-it attempts. Trained on actual go attempts."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.preprocessing import StandardScaler

from fda.config import MODELS_DIR
from fda.data.features import conversion_features

MODEL_PATH = MODELS_DIR / "conversion.joblib"
METRICS_PATH = MODELS_DIR / "conversion_metrics.json"


def train(pbp: pd.DataFrame, test_season: int) -> dict:
    go = pbp[(pbp["down"] == 4) & (pbp["play_type"].isin(["pass", "run"]))].copy()
    go = go[go["yardline_100"].notna() & go["ydstogo"].notna()]
    go["converted"] = (go["fourth_down_converted"].fillna(0) == 1).astype("int8")

    train_df = go[go["season"] != test_season]
    test_df = go[go["season"] == test_season]

    X_train = conversion_features(train_df).values
    y_train = train_df["converted"].values
    X_test = conversion_features(test_df).values
    y_test = test_df["converted"].values

    scaler = StandardScaler().fit(X_train)
    clf = LogisticRegression(C=1.0, max_iter=200)
    clf.fit(scaler.transform(X_train), y_train)

    pred = clf.predict_proba(scaler.transform(X_test))[:, 1]
    metrics = {
        "test_plays": int(len(y_test)),
        "test_log_loss": float(log_loss(y_test, pred.clip(1e-6, 1 - 1e-6))),
        "test_brier": float(brier_score_loss(y_test, pred)),
        "overall_convert_rate": float(go["converted"].mean()),
        "train_plays": int(len(y_train)),
    }
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"scaler": scaler, "clf": clf}, MODEL_PATH)
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)
    return metrics


def load():
    return joblib.load(MODEL_PATH)


def predict(model, df: pd.DataFrame) -> np.ndarray:
    feats = conversion_features(df).values
    return model["clf"].predict_proba(model["scaler"].transform(feats))[:, 1]
