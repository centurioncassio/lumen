"""Runtime settings read from the environment."""

import os
from pathlib import Path


def duckdb_path() -> Path:
    return Path(os.environ.get("LUMEN_DUCKDB_PATH", "data/lumen.duckdb"))
