import shutil
from pathlib import Path

import duckdb

from lumen.ingestion.pipeline import run_ingestion

from .conftest import TABLES


def test_ingestion_downloads_once_and_is_idempotent(source_dir: Path, tmp_path: Path) -> None:
    calls: list[Path] = []
    raw_dir, database = tmp_path / "raw", tmp_path / "lumen.duckdb"

    def download(destination: Path) -> None:
        calls.append(destination)
        for name in TABLES:
            shutil.copy(source_dir / name, destination / name)

    args = (raw_dir, database, tmp_path / "manifest.sha256", TABLES, download)
    first = run_ingestion(*args)
    second = run_ingestion(*args)

    assert first == second == {"order_items": 3, "orders": 2}
    assert len(calls) == 1, "files already present and valid must not be downloaded again"
    with duckdb.connect(str(database), read_only=True) as connection:
        tables = connection.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'raw' "
            "ORDER BY table_name"
        ).fetchall()
    assert tables == [("order_items",), ("orders",)]
