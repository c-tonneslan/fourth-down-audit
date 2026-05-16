"""Download nflverse pbp parquet for the seasons we care about + ingest to DuckDB."""
from __future__ import annotations

import argparse
import sys

from fda.config import SEASONS_SCORE
from fda.data.download import fetch_games, fetch_seasons
from fda.data.ingest import build_duckdb


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--seasons", type=int, nargs="*", default=SEASONS_SCORE)
    p.add_argument("--skip-ingest", action="store_true")
    args = p.parse_args()

    print(f"Fetching seasons: {args.seasons}", flush=True)
    fetch_seasons(args.seasons)
    fetch_games()

    if not args.skip_ingest:
        print("Ingesting into DuckDB...", flush=True)
        build_duckdb(args.seasons)
        print("Done.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
