"""Dashboard KPIs (ADR-0011) checked against an independent computation from the raw CSVs."""

import csv
from collections import defaultdict
from collections.abc import Iterator
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from lumen.kpis.overview import revenue_by_state, summary, top_categories
from lumen.kpis.period import Period
from lumen.kpis.revenue import monthly_revenue
from lumen.settings import open_readonly

SAMPLE_DIR = Path(__file__).parents[1] / "fixtures" / "olist_sample"
NON_REVENUE = ("canceled", "unavailable")
PERIOD_2017 = Period(date(2017, 1, 1), date(2017, 12, 31))


def _read(name: str) -> list[dict[str, str]]:
    with (SAMPLE_DIR / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _orders(period: Period) -> dict[str, dict[str, str]]:
    def inside(row: dict[str, str]) -> bool:
        day = date.fromisoformat(row["order_purchase_timestamp"][:10])
        after_start = period.start is None or day >= period.start
        return after_start and (period.end is None or day <= period.end)

    return {r["order_id"]: r for r in _read("olist_orders_dataset.csv") if inside(r)}


def _revenue_orders(period: Period) -> dict[str, dict[str, str]]:
    return {k: r for k, r in _orders(period).items() if r["order_status"] not in NON_REVENUE}


def _item_value() -> dict[str, Decimal]:
    value: dict[str, Decimal] = defaultdict(Decimal)
    for row in _read("olist_order_items_dataset.csv"):
        value[row["order_id"]] += Decimal(row["price"]) + Decimal(row["freight_value"])
    return value


@pytest.fixture
def connection(sample_marts_db: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    with open_readonly(sample_marts_db) as conn:
        yield conn


@pytest.mark.parametrize("period", [Period(), PERIOD_2017], ids=["all", "2017"])
def test_summary_matches_independent_computation(
    connection: duckdb.DuckDBPyConnection, period: Period
) -> None:
    orders = _orders(period)
    revenue_orders = _revenue_orders(period)
    value = _item_value()
    revenue = sum((value[k] for k in revenue_orders), start=Decimal(0))
    delivered = [r for r in orders.values() if r["order_delivered_customer_date"]]
    late = [
        r
        for r in delivered
        if r["order_delivered_customer_date"][:10] > r["order_estimated_delivery_date"][:10]
    ]
    latest: dict[str, tuple[datetime, int]] = {}
    for row in _read("olist_order_reviews_dataset.csv"):
        answered = datetime.fromisoformat(row["review_answer_timestamp"])
        if row["order_id"] in orders and (
            row["order_id"] not in latest or answered > latest[row["order_id"]][0]
        ):
            latest[row["order_id"]] = (answered, int(row["review_score"]))
    scores = [score for _, score in latest.values()]

    actual = summary(connection, period)

    assert actual.revenue == revenue
    assert actual.orders == len(revenue_orders)
    assert actual.average_ticket == (revenue / len(revenue_orders)).quantize(Decimal("0.01"))
    assert actual.delivered == len(delivered)
    assert actual.late == len(late)
    assert actual.late_rate == pytest.approx(len(late) / len(delivered))
    assert actual.reviewed == len(scores)
    assert actual.average_review == pytest.approx(sum(scores) / len(scores))


def test_top_categories_match_independent_computation(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    # All time and every category: the sample's only canceled order with items is from 2018.
    revenue_orders = _revenue_orders(Period())
    translation = {
        r["product_category_name"]: r["product_category_name_english"]
        for r in _read("product_category_name_translation.csv")
    }
    category = {}
    for row in _read("olist_products_dataset.csv"):
        name = row["product_category_name"]
        category[row["product_id"]] = translation.get(name, name) if name else "unknown"
    expected: dict[str, Decimal] = defaultdict(Decimal)
    for row in _read("olist_order_items_dataset.csv"):
        if row["order_id"] in revenue_orders:
            expected[category[row["product_id"]]] += Decimal(row["price"]) + Decimal(
                row["freight_value"]
            )
    ranked = sorted(expected.items(), key=lambda kv: (-kv[1], kv[0]))

    actual = top_categories(connection, limit=len(ranked) + 1)

    assert [(c.name, c.revenue) for c in actual] == ranked
    assert [(c.name, c.revenue) for c in top_categories(connection, limit=3)] == ranked[:3]


def test_revenue_by_state_matches_independent_computation(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    state = {r["customer_id"]: r["customer_state"] for r in _read("olist_customers_dataset.csv")}
    value = _item_value()
    expected: dict[str, Decimal] = defaultdict(Decimal)
    for order_id, row in _revenue_orders(Period()).items():
        expected[state[row["customer_id"]]] += value[order_id]

    actual = {g.name: g.revenue for g in revenue_by_state(connection)}

    assert actual == dict(expected)


def test_monthly_revenue_respects_period(connection: duckdb.DuckDBPyConnection) -> None:
    every_month = monthly_revenue(connection)

    in_2017 = monthly_revenue(connection, PERIOD_2017)

    assert in_2017 == [m for m in every_month if m.month.year == 2017]
    assert in_2017


def test_empty_period_has_no_ratios(connection: duckdb.DuckDBPyConnection) -> None:
    empty = summary(connection, Period(date(2030, 1, 1), date(2030, 12, 31)))

    assert (empty.orders, empty.revenue) == (0, Decimal(0))
    assert empty.average_ticket is None and empty.late_rate is None
    assert empty.average_review is None
