"""Ingestion orchestration: download (if needed) -> verify checksums -> load raw."""

from collections.abc import Callable
from pathlib import Path

import duckdb

from lumen.ingestion.checksums import read_manifest, verify
from lumen.ingestion.load import load_raw

Downloader = Callable[[Path], None]


def run_ingestion(
    raw_dir: Path,
    database_path: Path,
    manifest_path: Path,
    tables: dict[str, str],
    download: Downloader,
) -> dict[str, int]:
    """Download only when files are missing, always verify, then load. Returns row counts."""
    manifest = read_manifest(manifest_path)
    if not all((raw_dir / name).is_file() for name in manifest):
        raw_dir.mkdir(parents=True, exist_ok=True)
        download(raw_dir)
    verify(raw_dir, manifest)

    database_path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(database_path)) as connection:
        return load_raw(connection, raw_dir, tables)
