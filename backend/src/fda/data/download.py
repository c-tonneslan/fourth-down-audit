"""Pull nflverse play-by-play parquet + games metadata."""
from __future__ import annotations

from pathlib import Path

import requests
from tqdm import tqdm

from fda.config import GAMES_URL, PBP_URL, RAW_DIR


def _download(url: str, dest: Path, chunk: int = 1 << 16) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length", 0))
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f, tqdm(
            total=total, unit="B", unit_scale=True, desc=dest.name, leave=False
        ) as bar:
            for piece in r.iter_content(chunk_size=chunk):
                f.write(piece)
                bar.update(len(piece))
        tmp.rename(dest)


def fetch_pbp(season: int) -> Path:
    out = RAW_DIR / f"pbp_{season}.parquet"
    _download(PBP_URL.format(season=season), out)
    return out


def fetch_games() -> Path:
    out = RAW_DIR / "games.csv"
    _download(GAMES_URL, out)
    return out


def fetch_seasons(seasons: list[int]) -> list[Path]:
    return [fetch_pbp(s) for s in seasons]
