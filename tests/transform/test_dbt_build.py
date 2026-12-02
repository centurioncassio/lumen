"""`dbt build` (models + data tests) on the versioned sample, reconciled against raw."""

from pathlib import Path

import duckdb
import pytest
from dbt.cli.main import dbtRunner

from lumen.ingestion.pipeline import run_ingestion
from lumen.ingestion.sources import RAW_TABLES

REPO_ROOT = Path(__file__).parents[2]
SAMPLE_DIR = REPO_ROOT / "tests" / "fixtures" / "olist_sample"
DBT_DIR = REPO_ROOT / "transform"


def _never_download(_: Path) -> None:
    raise AssertionError("the sample is versioned; nothing may be downloaded")


@pytest.fixture(scope="module")
def built_db(tmp_path_factory: pytest.TempPathFactory) -> Path:
    database = tmp_path_factory.mktemp("dbt") / "lumen.duckdb"
    run_ingestion(SAMPLE_DIR, database, SAMPLE_DIR / "olist.sha256", RAW_TABLES, _never_download)
    with pytest.MonkeyPatch.context() as env:
        env.setenv("LUMEN_DUCKDB_PATH", str(database))
        result = dbtRunner().invoke(
            ["build", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR), "--quiet"]
        )
    assert result.success, f"dbt build failed: {result.exception}"
    return database


def _scalar(database: Path, sql: str) -> object:
    # Same (default) configuration as dbt-duckdb's in-process connection, which
    # DuckDB requires for a second connection to the same file.
    with duckdb.connect(str(database)) as connection:
        row = connection.execute(sql).fetchone()
    assert row is not None
    return row[0]


@pytest.mark.parametrize(
    ("raw_sql", "mart_sql"),
    [
        ("SELECT count(*) FROM raw.orders", "SELECT count(*) FROM marts.fct_orders"),
        ("SELECT count(*) FROM raw.order_items", "SELECT sum(items_count) FROM marts.fct_orders"),
        (
            "SELECT round(sum(price), 2)::DECIMAL(18, 2) FROM raw.order_items",
            "SELECT sum(items_value)::DECIMAL(18, 2) FROM marts.fct_orders",
        ),
        (
            "SELECT round(sum(payment_value), 2)::DECIMAL(18, 2) FROM raw.order_payments",
            "SELECT sum(payment_value)::DECIMAL(18, 2) FROM marts.fct_orders",
        ),
    ],
    ids=["orders", "items", "items_value", "payment_value"],
)
def test_fct_orders_reconciles_with_raw(built_db: Path, raw_sql: str, mart_sql: str) -> None:
    assert _scalar(built_db, mart_sql) == _scalar(built_db, raw_sql)


def test_dim_date_covers_every_purchase_date(built_db: Path) -> None:
    missing = _scalar(
        built_db,
        "SELECT count(*) FROM marts.fct_orders f "
        "WHERE NOT EXISTS (SELECT 1 FROM marts.dim_date d WHERE d.date_day = f.purchase_date)",
    )
    assert missing == 0
