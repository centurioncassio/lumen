"""Bounded execution of validated SQL: row limit and timeout (ADR-0007)."""

import threading
from dataclasses import dataclass
from typing import Any

import duckdb


class QueryTimeoutError(Exception):
    """The query exceeded the time budget and was interrupted."""


@dataclass(frozen=True)
class QueryResult:
    columns: list[str]
    rows: list[tuple[Any, ...]]  # Any: DuckDB cell
    truncated: bool


def execute_bounded(
    connection: duckdb.DuckDBPyConnection, sql: str, *, max_rows: int, timeout_s: float
) -> QueryResult:
    """Run `sql` on a dedicated cursor; return at most `max_rows` rows.

    The cursor is interrupted after `timeout_s`, without affecting other users of the
    connection. Database errors propagate as `duckdb.Error`.
    """
    cursor = connection.cursor()
    timer = threading.Timer(timeout_s, cursor.interrupt)
    timer.start()
    try:
        cursor.execute(sql)
        columns = [column[0] for column in cursor.description or []]
        rows = cursor.fetchmany(max_rows + 1)
    except duckdb.InterruptException as error:
        raise QueryTimeoutError(f"Query exceeded {timeout_s:g}s and was interrupted.") from error
    finally:
        timer.cancel()
        cursor.close()
    return QueryResult(columns=columns, rows=rows[:max_rows], truncated=len(rows) > max_rows)
