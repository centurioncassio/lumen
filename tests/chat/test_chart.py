"""Automatic chart rule: line for time series, bars for categories, none for scalars."""

from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from lumen.chat.chart import MAX_CATEGORIES, ChartKind, ChartSpec, choose_chart
from lumen.chat.executor import QueryResult


def _result(columns: list[str], rows: list[tuple[Any, ...]]) -> QueryResult:
    return QueryResult(columns=columns, rows=rows, truncated=False)


def test_date_series_is_a_line() -> None:
    result = _result(
        ["mes", "receita"], [(date(2017, 1, 1), Decimal("1.5")), (date(2017, 2, 1), Decimal("2"))]
    )

    assert choose_chart(result) == ChartSpec(ChartKind.LINE, "mes", "receita")


def test_integer_period_column_is_a_line() -> None:
    result = _result(["month", "receita"], [(1, 10.0), (2, 20.0)])

    assert choose_chart(result) == ChartSpec(ChartKind.LINE, "month", "receita")


def test_categories_are_bars_using_first_numeric_column() -> None:
    result = _result(["categoria", "nome", "receita"], [("a", "x", 3), ("b", "y", 5)])

    assert choose_chart(result) == ChartSpec(ChartKind.BAR, "categoria", "receita")


@pytest.mark.parametrize(
    "result",
    [
        _result(["receita"], [(Decimal("10"),)]),  # scalar
        _result(["estado", "ticket"], [("SP", 1.0)]),  # single row
        _result(["a", "b"], [("x", "y"), ("z", "w")]),  # nothing numeric
        _result(["id", "v"], [(1, 2), (2, 3)]),  # integer x that is not a period
        _result(["monthly_id", "v"], [(1, 2), (2, 3)]),  # period word only as a prefix
        _result(["month", "v"], [(True, 2), (False, 3)]),  # booleans are not periods
        _result(["c", "v"], [(None, 1), ("b", 2)]),  # null category
        _result(["c", "v"], [(str(i), i) for i in range(MAX_CATEGORIES + 1)]),  # too many
    ],
)
def test_no_chart(result: QueryResult) -> None:
    assert choose_chart(result) is None
