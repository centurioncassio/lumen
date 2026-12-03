"""CLI: `uv run python -m lumen.ingestion`."""

from pathlib import Path

from dotenv import load_dotenv

from lumen.ingestion.kaggle import download_olist
from lumen.ingestion.pipeline import run_ingestion
from lumen.ingestion.sources import RAW_TABLES
from lumen.settings import duckdb_path

DATA_DIR = Path("data")


def main() -> None:
    load_dotenv(Path(".env"))
    counts = run_ingestion(
        raw_dir=DATA_DIR / "raw",
        database_path=duckdb_path(),
        manifest_path=DATA_DIR / "olist.sha256",
        tables=RAW_TABLES,
        download=download_olist,
    )
    for table, count in counts.items():
        print(f"raw.{table}: {count} rows")


if __name__ == "__main__":
    main()
