"""`dbt build` (models + data tests) on the versioned sample, reconciled against raw.

The build itself (and its data tests) runs in the `sample_marts_db` fixture."""

from pathlib import Path

import pytest

from lumen.settings import open_readonly


def _scalar(database: Path, sql: str) -> object:
    with open_readonly(database) as connection:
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
def test_fct_orders_reconciles_with_raw(sample_marts_db: Path, raw_sql: str, mart_sql: str) -> None:
    assert _scalar(sample_marts_db, mart_sql) == _scalar(sample_marts_db, raw_sql)


def test_dim_date_covers_every_purchase_date(sample_marts_db: Path) -> None:
    missing = _scalar(
        sample_marts_db,
        "SELECT count(*) FROM marts.fct_orders f "
        "WHERE NOT EXISTS (SELECT 1 FROM marts.dim_date d WHERE d.date_day = f.purchase_date)",
    )
    assert missing == 0
