"""Paths and constants shared across the pipeline + API."""
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = BACKEND_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
MODELS_DIR = BACKEND_ROOT / "models"
DUCKDB_PATH = DATA_DIR / "fda.duckdb"

# nflverse release endpoints (public, no auth).
PBP_URL = (
    "https://github.com/nflverse/nflverse-data/releases/download/pbp/"
    "play_by_play_{season}.parquet"
)
GAMES_URL = "https://github.com/nflverse/nfldata/raw/master/data/games.csv"

SEASONS_TRAIN = list(range(2018, 2024))  # 2018-2023 train
SEASONS_SCORE = list(range(2018, 2025))  # 2018-2024 visible in UI
SEASON_TEST = 2024  # held-out for log-loss target
