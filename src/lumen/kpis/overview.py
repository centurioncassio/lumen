"""Dashboard KPIs beyond monthly revenue. Definitions in ADR-0011."""

from dataclasses import dataclass
from decimal import Decimal

import duckdb

from lumen.kpis.period import ALL_TIME, Period, period_clause
from lumen.kpis.revenue import NON_REVENUE_STATUSES

_REVENUE_FILTER = "order_status NOT IN (SELECT unnest(?::VARCHAR[]))"


@dataclass(frozen=True)
class Summary:
    revenue: Decimal
    orders: int
    average_ticket: Decimal | None
    delivered: int
    late: int
    late_rate: float | None
    reviewed: int
    average_review: float | None


@dataclass(frozen=True)
class GroupRevenue:
    name: str
    revenue: Decimal
    orders: int


def summary(connection: duckdb.DuckDBPyConnection, period: Period = ALL_TIME) -> Summary:
    """Headline KPIs for the period (by purchase date)."""
    row = connection.execute(
        f"""
        SELECT
            coalesce(sum(order_value) FILTER (WHERE {_REVENUE_FILTER}), 0),
            count(*) FILTER (WHERE {_REVENUE_FILTER}),
            count(*) FILTER (WHERE delivered_to_customer_at IS NOT NULL),
            count(*) FILTER (WHERE is_late),
            count(review_score),
            avg(review_score)
        FROM marts.fct_orders
        WHERE {period_clause("purchase_date")}
        """,
        [list(NON_REVENUE_STATUSES), list(NON_REVENUE_STATUSES), *period.params()],
    ).fetchone()
    assert row is not None
    revenue, orders, delivered, late, reviewed, average_review = row
    revenue = Decimal(revenue)
    return Summary(
        revenue=revenue,
        orders=int(orders),
        average_ticket=(revenue / orders).quantize(Decimal("0.01")) if orders else None,
        delivered=int(delivered),
        late=int(late),
        late_rate=late / delivered if delivered else None,
        reviewed=int(reviewed),
        average_review=float(average_review) if average_review is not None else None,
    )


def top_categories(
    connection: duckdb.DuckDBPyConnection, period: Period = ALL_TIME, limit: int = 10
) -> list[GroupRevenue]:
    """Categories by item revenue (price + freight), revenue-generating orders only."""
    rows = connection.execute(
        f"""
        SELECT p.category_name, sum(i.price + i.freight_value), count(DISTINCT i.order_id)
        FROM marts.fct_order_items AS i
        JOIN marts.dim_product AS p ON p.product_id = i.product_id
        WHERE i.{_REVENUE_FILTER} AND {period_clause("i.purchase_date")}
        GROUP BY p.category_name
        ORDER BY 2 DESC, 1
        LIMIT ?
        """,
        [list(NON_REVENUE_STATUSES), *period.params(), limit],
    ).fetchall()
    return [GroupRevenue(name=n, revenue=Decimal(r), orders=int(c)) for n, r, c in rows]


def revenue_by_state(
    connection: duckdb.DuckDBPyConnection, period: Period = ALL_TIME
) -> list[GroupRevenue]:
    """Revenue (ADR-0010) by customer state, highest first."""
    rows = connection.execute(
        f"""
        SELECT c.customer_state, sum(f.order_value), count(*)
        FROM marts.fct_orders AS f
        JOIN marts.dim_customer AS c ON c.customer_id = f.customer_id
        WHERE f.{_REVENUE_FILTER} AND {period_clause("f.purchase_date")}
        GROUP BY c.customer_state
        ORDER BY 2 DESC, 1
        """,
        [list(NON_REVENUE_STATUSES), *period.params()],
    ).fetchall()
    return [GroupRevenue(name=n, revenue=Decimal(r), orders=int(c)) for n, r, c in rows]
