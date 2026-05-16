"""Expected net punt yardage by yardline_100 bucket.

Net = punt distance - return yards. We compute the empirical mean per
field-position bucket so coffin-corner punts from close to midfield aren't
treated like a 45-yard boomer.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from fda.config import MODELS_DIR

MODEL_PATH = MODELS_DIR / "punt.joblib"
METRICS_PATH = MODELS_DIR / "punt_metrics.json"


def _bucket(yardline_100: np.ndarray) -> np.ndarray:
    # Buckets of 5 yards, clamped to 30..95.
    yl = np.clip(yardline_100.astype(int), 30, 95)
    return (yl // 5) * 5


def train(pbp: pd.DataFrame) -> dict:
    punts = pbp[(pbp["play_type"] == "punt") & (pbp["yardline_100"].notna())].copy()
    # Net yards = kick_distance - return_yards (when both available).
    kd = punts["kick_distance"].fillna(40).astype(float)
    ry = punts["return_yards"].fillna(0).astype(float)
    blocked = punts["punt_blocked"].fillna(0).astype(int)
    net = (kd - ry).where(blocked == 0, 0.0)  # blocked: ~0 net
    punts["net"] = net

    punts["bucket"] = _bucket(punts["yardline_100"].values)
    by_bucket = punts.groupby("bucket")["net"].agg(["mean", "count"]).reset_index()

    p_blocked = float(blocked.mean())
    overall_mean = float(net.mean())

    table = {int(r["bucket"]): float(r["mean"]) for _, r in by_bucket.iterrows()}

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"table": table, "overall": overall_mean, "p_blocked": p_blocked}, MODEL_PATH)
    metrics = {
        "punts": int(len(punts)),
        "overall_net_yards": overall_mean,
        "p_blocked": p_blocked,
        "by_bucket": {int(r["bucket"]): float(r["mean"]) for _, r in by_bucket.iterrows()},
    }
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)
    return metrics


def load():
    return joblib.load(MODEL_PATH)


def expected_net(model, yardline_100: np.ndarray) -> np.ndarray:
    bucks = _bucket(yardline_100)
    table = model["table"]
    overall = model["overall"]
    return np.array([table.get(int(b), overall) for b in bucks])
