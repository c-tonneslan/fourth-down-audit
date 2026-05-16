"""Train WP, conversion, FG, and punt models."""
from __future__ import annotations

import json
import sys

import duckdb

from fda.config import DUCKDB_PATH, SEASON_TEST
from fda.model import conversion as conv
from fda.model import fg, punt, wp


def main() -> int:
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    pbp = con.execute("SELECT * FROM pbp").fetchdf()
    con.close()
    print(f"Loaded {len(pbp):,} plays.", flush=True)

    print("Training WP model...", flush=True)
    wp_metrics = wp.train(pbp, test_season=SEASON_TEST)
    print(json.dumps(wp_metrics, indent=2))

    print("Training conversion model...", flush=True)
    conv_metrics = conv.train(pbp, test_season=SEASON_TEST)
    print(json.dumps(conv_metrics, indent=2))

    print("Training FG model...", flush=True)
    fg_metrics = fg.train(pbp, test_season=SEASON_TEST)
    print(json.dumps(fg_metrics, indent=2))

    print("Computing punt net distance table...", flush=True)
    punt_metrics = punt.train(pbp)
    print(json.dumps(punt_metrics, indent=2))

    print("Done. Models saved to backend/models/.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
