"""Monthly revenue KPI checked against an independent computation from the raw CSV files."""

import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

import duckdb

from lumen.kpis.revenue import monthly_revenue

SAMPLE_DIR = Path(__file__).parents[1] / "fixtures" / "olist_sample"


def _expected_from_csv() -> dict[date, tuple[Decimal, int]]:
    """Recompute ADR-0010 straight from the CSVs, without DuckDB or dbt."""
    with (SAMPLE_DIR / "olist_orders_dataset.csv").open(encoding="utf-8", newline="") as file:
        orders = {
            row["order_id"]: date.fromisoformat(row["order_purchase_timestamp"][:7] + "-01")
            for row in csv.DictReader(file)
            if row["order_status"] not in ("canceled", "unavailable")
        }
    value: dict[str, Decimal] = defaultdict(Decimal)
    with (SAMPLE_DIR / "olist_order_items_dataset.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            value[row["order_id"]] += Decimal(row["price"]) + Decimal(row["freight_value"])
    expected: dict[date, tuple[Decimal, int]] = {}
    for order_id, month in orders.items():
        revenue, count = expected.get(month, (Decimal(0), 0))
        expected[month] = (revenue + value[order_id], count + 1)
    return expected


def test_monthly_revenue_matches_independent_computation(sample_marts_db: Path) -> None:
    with duckdb.connect(str(sample_marts_db), read_only=True) as connection:
        actual = {row.month: (row.revenue, row.orders) for row in monthly_revenue(connection)}

    assert actual == _expected_from_csv()


def test_monthly_revenue_excludes_canceled_and_unavailable(sample_marts_db: Path) -> None:
    with duckdb.connect(str(sample_marts_db), read_only=True) as connection:
        kpi_orders = sum(row.orders for row in monthly_revenue(connection))
        row = connection.execute(
            "SELECT count(*) FROM marts.fct_orders "
            "WHERE order_status NOT IN ('canceled', 'unavailable')"
        ).fetchone()
    assert row is not None
    assert kpi_orders == row[0]
