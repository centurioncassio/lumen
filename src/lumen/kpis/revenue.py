"""Revenue KPIs. Definition in ADR-0010."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Final

import duckdb

from lumen.kpis.period import ALL_TIME, Period, period_clause

NON_REVENUE_STATUSES: Final = ("canceled", "unavailable")


@dataclass(frozen=True)
class MonthlyRevenue:
    month: date
    revenue: Decimal
    orders: int


def monthly_revenue(
    connection: duckdb.DuckDBPyConnection, period: Period = ALL_TIME
) -> list[MonthlyRevenue]:
    """Revenue (items + freight) and order count per purchase month, excluding non-revenue
    statuses. Months with no revenue-generating order are omitted."""
    sql = """
        SELECT d.month_start, sum(f.order_value), count(*)
        FROM marts.fct_orders AS f
        JOIN marts.dim_date AS d ON d.date_day = f.purchase_date
        WHERE f.order_status NOT IN (SELECT unnest(?::VARCHAR[]))
          AND {period}
        GROUP BY d.month_start
        ORDER BY d.month_start
        """.format(period=period_clause("f.purchase_date"))
    rows = connection.execute(sql, [list(NON_REVENUE_STATUSES), *period.params()]).fetchall()
    return [MonthlyRevenue(month=m, revenue=Decimal(r), orders=int(n)) for m, r, n in rows]
