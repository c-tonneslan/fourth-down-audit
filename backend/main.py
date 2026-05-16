"""Vercel/uvicorn entrypoint. Re-exports the FastAPI app from src/fda/api/main.py."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from fda.api.main import app  # noqa: E402, F401
