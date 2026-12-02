"""The versioned Olist sample loads through the real ingestion pipeline with no orphan keys."""

from pathlib import Path

import duckdb
import pytest

from lumen.ingestion.pipeline import run_ingestion
from lumen.ingestion.sources import RAW_TABLES

SAMPLE_DIR = Path(__file__).parents[1] / "fixtures" / "olist_sample"

# (child table, child column, parent table, parent column)
FOREIGN_KEYS = [
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "product_id"),
    ("order_items", "seller_id", "sellers", "seller_id"),
    ("order_payments", "order_id", "orders", "order_id"),
    ("order_reviews", "order_id", "orders", "order_id"),
    ("orders", "customer_id", "customers", "customer_id"),
]


def _never_download(_: Path) -> None:
    raise AssertionError("the sample is versioned; nothing may be downloaded")


@pytest.fixture(scope="module")
def sample_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    database = tmp_path_factory.mktemp("sample") / "lumen.duckdb"
    run_ingestion(SAMPLE_DIR, database, SAMPLE_DIR / "olist.sha256", RAW_TABLES, _never_download)
    return database


def test_sample_loads_every_raw_table(sample_db: Path) -> None:
    with duckdb.connect(str(sample_db), read_only=True) as connection:
        for table in RAW_TABLES.values():
            row = connection.execute(f'SELECT count(*) FROM raw."{table}"').fetchone()
            assert row is not None and row[0] > 0, f"raw.{table} is empty"


@pytest.mark.parametrize(("child", "child_col", "parent", "parent_col"), FOREIGN_KEYS)
def test_sample_has_no_orphan_keys(
    sample_db: Path, child: str, child_col: str, parent: str, parent_col: str
) -> None:
    with duckdb.connect(str(sample_db), read_only=True) as connection:
        row = connection.execute(
            f"SELECT count(*) FROM raw.{child} c "
            f"WHERE NOT EXISTS (SELECT 1 FROM raw.{parent} p WHERE p.{parent_col} = c.{child_col})"
        ).fetchone()
    assert row == (0,), f"orphan {child}.{child_col} -> {parent}.{parent_col}"
