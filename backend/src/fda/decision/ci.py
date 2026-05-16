"""Bootstrap confidence intervals for per-coach aggregate WP loss."""
from __future__ import annotations

import numpy as np
import pandas as pd


def bootstrap_coach_totals(
    scored: pd.DataFrame,
    by: list[str],
    n_iter: int = 2000,
    seed: int = 42,
) -> pd.DataFrame:
    """For each `by` group (e.g. ['coach', 'season']) compute mean and bootstrap
    5th/95th percentile of total WP loss across that group's 4th-down plays.

    We resample plays with replacement *within* the group, keeping the group size
    constant per draw. This gives us a sampling distribution of the group total.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for keys, g in scored.groupby(by, sort=False):
        loss = g["wp_loss"].values.astype("float32")
        actual = g["actual_decision"].values
        rec = g["recommendation"].values
        n = len(loss)
        if n == 0:
            continue
        # Bootstrap totals.
        idx = rng.integers(0, n, size=(n_iter, n))
        totals = loss[idx].sum(axis=1)
        means = loss[idx].mean(axis=1)
        result = {b: v for b, v in zip(by, keys if isinstance(keys, tuple) else (keys,))}
        result.update({
            "plays": int(n),
            "total_wp_loss": float(loss.sum()),
            "mean_wp_loss": float(loss.mean()),
            "total_ci_lo": float(np.percentile(totals, 5)),
            "total_ci_hi": float(np.percentile(totals, 95)),
            "mean_ci_lo": float(np.percentile(means, 5)),
            "mean_ci_hi": float(np.percentile(means, 95)),
            "agreement_rate": float((actual == rec).mean()),
            "n_go": int((actual == "go").sum()),
            "n_punt": int((actual == "punt").sum()),
            "n_fg": int((actual == "fg").sum()),
            "rec_go": int((rec == "go").sum()),
            "rec_punt": int((rec == "punt").sum()),
            "rec_fg": int((rec == "fg").sum()),
        })
        rows.append(result)
    return pd.DataFrame(rows)
