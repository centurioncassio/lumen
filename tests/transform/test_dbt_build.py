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
        ("SELECT count(*) FROM raw.customers", "SELECT count(*) FROM marts.dim_customer"),
        ("SELECT count(*) FROM raw.sellers", "SELECT count(*) FROM marts.dim_seller"),
        ("SELECT count(*) FROM raw.products", "SELECT count(*) FROM marts.dim_product"),
        ("SELECT count(*) FROM raw.order_items", "SELECT count(*) FROM marts.fct_order_items"),
        (
            "SELECT round(sum(price), 2)::DECIMAL(18, 2) FROM raw.order_items",
            "SELECT sum(price)::DECIMAL(18, 2) FROM marts.fct_order_items",
        ),
        (
            "SELECT count(DISTINCT order_id) FROM raw.order_reviews",
            "SELECT count(review_score) FROM marts.fct_orders",
        ),
    ],
    ids=[
        "orders",
        "items",
        "items_value",
        "payment_value",
        "customers",
        "sellers",
        "products",
        "order_items",
        "order_items_value",
        "reviewed_orders",
    ],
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


def test_delivery_delay_matches_independent_calculation(sample_marts_db: Path) -> None:
    mismatches = _scalar(
        sample_marts_db,
        "SELECT count(*) FROM raw.orders o JOIN marts.fct_orders f USING (order_id) "
        "WHERE f.delivery_delay_days IS DISTINCT FROM "
        "(o.order_delivered_customer_date::DATE - o.order_estimated_delivery_date::DATE) "
        "OR f.is_late IS DISTINCT FROM "
        "(o.order_delivered_customer_date::DATE > o.order_estimated_delivery_date::DATE)",
    )
    assert mismatches == 0


def test_review_score_is_the_latest_answered_review(sample_marts_db: Path) -> None:
    mismatches = _scalar(
        sample_marts_db,
        "SELECT count(*) FROM marts.fct_orders f WHERE f.review_score IS DISTINCT FROM ("
        "SELECT r.review_score FROM raw.order_reviews r WHERE r.order_id = f.order_id "
        "ORDER BY r.review_answer_timestamp DESC LIMIT 1)",
    )
    assert mismatches == 0


def test_every_product_has_a_category(sample_marts_db: Path) -> None:
    assert (
        _scalar(
            sample_marts_db, "SELECT count(*) FROM marts.dim_product WHERE category_name IS NULL"
        )
        == 0
    )
