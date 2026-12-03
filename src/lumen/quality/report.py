"""Data quality report over the marts: completeness, uniqueness, referential integrity,
validity and date range. Runs on the marts only, so it also works on the deployed database.

Each check counts offending rows. `ERROR` checks must be zero; `WARN` checks flag known
quirks of the source data that are kept, not hidden.
"""

import json
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Final

import duckdb


class Severity(StrEnum):
    ERROR = "error"
    WARN = "warn"


class Status(StrEnum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"


@dataclass(frozen=True)
class Check:
    name: str
    category: str
    severity: Severity
    bad_rows_sql: str  # returns one integer: offending rows
    total_sql: str  # returns one integer: rows checked


@dataclass(frozen=True)
class CheckResult:
    check: Check
    bad_rows: int
    total: int

    @property
    def status(self) -> Status:
        if self.bad_rows == 0:
            return Status.PASS
        return Status.FAIL if self.check.severity is Severity.ERROR else Status.WARN


@dataclass(frozen=True)
class DbtSummary:
    passed: int
    failed: int


@dataclass(frozen=True)
class QualityReport:
    results: list[CheckResult]
    first_purchase: date
    last_purchase: date
    dbt: DbtSummary | None

    def count(self, status: Status) -> int:
        return sum(r.status is status for r in self.results)


_ORDERS = "SELECT count(*) FROM marts.fct_orders"
_ITEMS = "SELECT count(*) FROM marts.fct_order_items"

CHECKS: Final[tuple[Check, ...]] = (
    Check(
        "Pedido com id nulo",
        "Completude",
        Severity.ERROR,
        "SELECT count(*) FROM marts.fct_orders WHERE order_id IS NULL",
        _ORDERS,
    ),
    Check(
        "Pedido sem data de compra",
        "Completude",
        Severity.ERROR,
        "SELECT count(*) FROM marts.fct_orders WHERE purchase_date IS NULL",
        _ORDERS,
    ),
    Check(
        "Entregue sem data de entrega",
        "Completude",
        Severity.WARN,
        "SELECT count(*) FROM marts.fct_orders "
        "WHERE order_status = 'delivered' AND delivered_to_customer_at IS NULL",
        "SELECT count(*) FROM marts.fct_orders WHERE order_status = 'delivered'",
    ),
    Check(
        "Produto sem categoria",
        "Completude",
        Severity.WARN,
        "SELECT count(*) FROM marts.dim_product WHERE category_name = 'unknown'",
        "SELECT count(*) FROM marts.dim_product",
    ),
    Check(
        "Pedido duplicado",
        "Unicidade",
        Severity.ERROR,
        "SELECT count(*) - count(DISTINCT order_id) FROM marts.fct_orders",
        _ORDERS,
    ),
    Check(
        "Item de pedido duplicado",
        "Unicidade",
        Severity.ERROR,
        "SELECT count(*) - count(DISTINCT (order_id, order_item_id)) FROM marts.fct_order_items",
        _ITEMS,
    ),
    Check(
        "Pedido sem cliente",
        "Integridade",
        Severity.ERROR,
        "SELECT count(*) FROM marts.fct_orders f WHERE NOT EXISTS "
        "(SELECT 1 FROM marts.dim_customer c WHERE c.customer_id = f.customer_id)",
        _ORDERS,
    ),
    Check(
        "Item sem produto",
        "Integridade",
        Severity.ERROR,
        "SELECT count(*) FROM marts.fct_order_items i WHERE NOT EXISTS "
        "(SELECT 1 FROM marts.dim_product p WHERE p.product_id = i.product_id)",
        _ITEMS,
    ),
    Check(
        "Item sem vendedor",
        "Integridade",
        Severity.ERROR,
        "SELECT count(*) FROM marts.fct_order_items i WHERE NOT EXISTS "
        "(SELECT 1 FROM marts.dim_seller s WHERE s.seller_id = i.seller_id)",
        _ITEMS,
    ),
    Check(
        "Pedido sem itens",
        "Integridade",
        Severity.WARN,
        "SELECT count(*) FROM marts.fct_orders WHERE items_count = 0",
        _ORDERS,
    ),
    Check(
        "Preço ou frete inválido",
        "Validade",
        Severity.ERROR,
        "SELECT count(*) FROM marts.fct_order_items WHERE price <= 0 OR freight_value < 0",
        _ITEMS,
    ),
    Check(
        "Nota fora de 1 a 5",
        "Validade",
        Severity.ERROR,
        "SELECT count(*) FROM marts.fct_orders WHERE review_score NOT BETWEEN 1 AND 5",
        "SELECT count(review_score) FROM marts.fct_orders",
    ),
    Check(
        "Entrega antes da compra",
        "Validade",
        Severity.ERROR,
        "SELECT count(*) FROM marts.fct_orders WHERE delivery_days < 0",
        "SELECT count(delivery_days) FROM marts.fct_orders",
    ),
)


def _scalar(connection: duckdb.DuckDBPyConnection, sql: str) -> int:
    row = connection.execute(sql).fetchone()
    assert row is not None
    return int(row[0])


def read_dbt_summary(run_results: Path) -> DbtSummary | None:
    """Pass/fail counts of the last `dbt build`, if its run_results.json exists."""
    if not run_results.exists():
        return None
    results = json.loads(run_results.read_text(encoding="utf-8"))["results"]
    return DbtSummary(
        passed=sum(r["status"] in ("success", "pass") for r in results),
        failed=sum(r["status"] in ("fail", "error") for r in results),
    )


def build_report(
    connection: duckdb.DuckDBPyConnection, run_results: Path | None = None
) -> QualityReport:
    results = [
        CheckResult(
            check=check,
            bad_rows=_scalar(connection, check.bad_rows_sql),
            total=_scalar(connection, check.total_sql),
        )
        for check in CHECKS
    ]
    row = connection.execute(
        "SELECT min(purchase_date), max(purchase_date) FROM marts.fct_orders"
    ).fetchone()
    assert row is not None
    return QualityReport(
        results=results,
        first_purchase=row[0],
        last_purchase=row[1],
        dbt=read_dbt_summary(run_results) if run_results else None,
    )


_STATUS_LABEL: Final = {Status.PASS: "OK", Status.WARN: "Atenção", Status.FAIL: "Falha"}


def _thousands(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def to_markdown(report: QualityReport) -> str:
    lines = [
        "# Relatório de qualidade de dados",
        "",
        f"- Período dos pedidos: {report.first_purchase} a {report.last_purchase}.",
        f"- Checks: {report.count(Status.PASS)} OK, {report.count(Status.WARN)} atenção, "
        f"{report.count(Status.FAIL)} falha.",
    ]
    if report.dbt is not None:
        lines.append(
            f"- Último dbt build: {report.dbt.passed} passaram, {report.dbt.failed} falharam."
        )
    lines += [
        "",
        "| Status | Categoria | Check | Linhas afetadas | Linhas verificadas |",
        "|---|---|---|---|---|",
        *(
            f"| {_STATUS_LABEL[r.status]} | {r.check.category} | {r.check.name} | "
            f"{_thousands(r.bad_rows)} | {_thousands(r.total)} |"
            for r in report.results
        ),
    ]
    return "\n".join(lines)
