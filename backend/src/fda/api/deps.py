"""Shared dependencies: read-only DuckDB connection per request."""
from __future__ import annotations

import duckdb

from fda.config import DUCKDB_PATH


def get_conn() -> duckdb.DuckDBPyConnection:
    """Open a fresh read-only connection per request. DuckDB handles concurrency
    well for read-only workloads; one connection per request is the simplest
    correct pattern. Closed automatically when the generator is finalized."""
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        yield con
    finally:
        con.close()
