from pathlib import Path

import pytest

from lumen.ingestion.checksums import write_manifest

TABLES = {"orders.csv": "orders", "items.csv": "order_items"}


@pytest.fixture
def source_dir(tmp_path: Path) -> Path:
    """Tiny CSV source with a matching checksum manifest."""
    directory = tmp_path / "source"
    directory.mkdir()
    (directory / "orders.csv").write_text("order_id,status\no1,delivered\no2,shipped\n")
    (directory / "items.csv").write_text("order_id,price\no1,10.5\no1,3.0\no2,7.25\n")
    write_manifest(tmp_path / "manifest.sha256", directory, list(TABLES))
    return directory
