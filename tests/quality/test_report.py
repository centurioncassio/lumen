"""Quality report: clean sample passes, injected defects are reported."""

import json
import shutil
from pathlib import Path

import duckdb
import pytest

from lumen.quality.report import (
    CHECKS,
    Status,
    build_report,
    read_dbt_summary,
    to_markdown,
)
from lumen.settings import open_readonly


@pytest.fixture
def defective_db(sample_marts_db: Path, tmp_path: Path) -> Path:
    """Copy of the sample marts with one duplicated order and one orphan item."""
    database = tmp_path / "defective.duckdb"
    shutil.copy(sample_marts_db, database)
    with duckdb.connect(str(database)) as connection:
        connection.execute("INSERT INTO marts.fct_orders SELECT * FROM marts.fct_orders LIMIT 1")
        connection.execute(
            "INSERT INTO marts.fct_order_items "
            "SELECT * REPLACE ('no-such-product' AS product_id, 99 AS order_item_id) "
            "FROM marts.fct_order_items LIMIT 1"
        )
    return database


def _statuses(database: Path) -> dict[str, Status]:
    with open_readonly(database) as connection:
        report = build_report(connection)
    return {r.check.name: r.status for r in report.results}


def test_clean_sample_has_no_failures(sample_marts_db: Path) -> None:
    statuses = _statuses(sample_marts_db)

    assert Status.FAIL not in statuses.values()
    assert len(statuses) == len(CHECKS)


def test_injected_defects_are_reported(defective_db: Path) -> None:
    statuses = _statuses(defective_db)

    assert statuses["Pedido duplicado"] is Status.FAIL
    assert statuses["Item sem produto"] is Status.FAIL
    failed = {name for name, status in statuses.items() if status is Status.FAIL}
    assert failed == {"Pedido duplicado", "Item sem produto"}


def test_markdown_lists_every_check_and_the_period(sample_marts_db: Path) -> None:
    with open_readonly(sample_marts_db) as connection:
        report = build_report(connection)

    text = to_markdown(report)

    assert all(check.name in text for check in CHECKS)
    assert str(report.first_purchase) in text and str(report.last_purchase) in text


def test_dbt_summary_counts_failures(tmp_path: Path) -> None:
    run_results = tmp_path / "run_results.json"
    statuses = ["success", "pass", "pass", "warn", "skipped", "fail", "error"]
    run_results.write_text(json.dumps({"results": [{"status": s} for s in statuses]}))

    summary = read_dbt_summary(run_results)

    assert summary is not None and (summary.passed, summary.failed) == (3, 2)
    assert read_dbt_summary(tmp_path / "missing.json") is None
