"""Runtime settings read from the environment, and the hardened database connection."""

import os
from pathlib import Path

import duckdb


def duckdb_path() -> Path:
    return Path(os.environ.get("LUMEN_DUCKDB_PATH", "data/lumen.duckdb"))


def open_readonly(path: Path) -> duckdb.DuckDBPyConnection:
    """Connection used by the app (ADR-0007): read-only, no file/network access from SQL,
    and settings locked so a query cannot relax them."""
    return duckdb.connect(
        str(path),
        read_only=True,
        config={"enable_external_access": False, "lock_configuration": True},
    )
