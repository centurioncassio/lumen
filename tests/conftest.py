"""Shared fixtures: the versioned sample loaded and transformed by dbt, once per session."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from lumen.ingestion.pipeline import run_ingestion
from lumen.ingestion.sources import RAW_TABLES

REPO_ROOT = Path(__file__).parents[1]
SAMPLE_DIR = REPO_ROOT / "tests" / "fixtures" / "olist_sample"
DBT_DIR = REPO_ROOT / "transform"


def _never_download(_: Path) -> None:
    raise AssertionError("the sample is versioned; nothing may be downloaded")


@pytest.fixture(scope="session")
def sample_marts_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """DuckDB file with raw (sample) + staging + marts, built by the real pipeline.

    dbt runs in a subprocess so no connection stays open in the test process.
    """
    database = tmp_path_factory.mktemp("marts") / "lumen.duckdb"
    run_ingestion(SAMPLE_DIR, database, SAMPLE_DIR / "olist.sha256", RAW_TABLES, _never_download)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "dbt.cli.main",
            "build",
            "--quiet",
            "--project-dir",
            str(DBT_DIR),
            "--profiles-dir",
            str(DBT_DIR),
        ],
        env={**os.environ, "LUMEN_DUCKDB_PATH": str(database)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"dbt build failed:\n{result.stdout}\n{result.stderr}"
    return database
