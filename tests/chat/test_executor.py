"""Database-level defenses, independent of the guard (defense in depth, ADR-0007)."""

from pathlib import Path

import duckdb
import pytest

from lumen.chat.executor import QueryTimeoutError, execute_bounded
from lumen.settings import open_readonly

HEAVY_QUERY = "SELECT sum(a.range * b.range) FROM range(300000) a, range(300000) b"


def test_row_limit_truncates_and_flags(sample_marts_db: Path) -> None:
    with open_readonly(sample_marts_db) as connection:
        result = execute_bounded(
            connection, "SELECT order_id FROM marts.fct_orders", max_rows=10, timeout_s=10
        )
    assert result.columns == ["order_id"]
    assert len(result.rows) == 10
    assert result.truncated


def test_small_result_is_not_flagged(sample_marts_db: Path) -> None:
    with open_readonly(sample_marts_db) as connection:
        result = execute_bounded(connection, "SELECT 1 AS x", max_rows=10, timeout_s=10)
    assert result.rows == [(1,)]
    assert not result.truncated


def test_timeout_interrupts_query_and_connection_stays_usable(sample_marts_db: Path) -> None:
    with open_readonly(sample_marts_db) as connection:
        with pytest.raises(QueryTimeoutError):
            execute_bounded(connection, HEAVY_QUERY, max_rows=10, timeout_s=0.2)
        assert connection.execute("SELECT 1").fetchone() == (1,)


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE marts.hack AS SELECT 1",
        "DELETE FROM marts.fct_orders",
        "SELECT * FROM read_csv('README.md')",
        "SET enable_external_access = true",
    ],
    ids=["write", "delete", "file_read", "unlock_setting"],
)
def test_database_refuses_even_if_guard_were_bypassed(sample_marts_db: Path, sql: str) -> None:
    with open_readonly(sample_marts_db) as connection, pytest.raises(duckdb.Error):
        execute_bounded(connection, sql, max_rows=10, timeout_s=10)
