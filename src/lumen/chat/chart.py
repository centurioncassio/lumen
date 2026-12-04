"""Automatic chart rule for a chat result: time series -> line, categories -> bars, else none."""

import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Final

from lumen.chat.executor import QueryResult

MAX_CATEGORIES: Final = 30
# Integer period columns (e.g. `d.month`, `year`) also make a time series.
_PERIOD_NAME = re.compile(
    r"^(month|mes|mês|year|ano|week|semana|day|dia|quarter|trimestre)$", re.IGNORECASE
)


class ChartKind(StrEnum):
    LINE = "line"
    BAR = "bar"


@dataclass(frozen=True)
class ChartSpec:
    kind: ChartKind
    x: str
    y: str


def _is_number(value: Any) -> bool:  # Any: DuckDB cell
    return isinstance(value, int | float | Decimal) and not isinstance(value, bool)


def _column(result: QueryResult, index: int) -> list[Any]:  # Any: DuckDB cell
    return [row[index] for row in result.rows]


def choose_chart(result: QueryResult) -> ChartSpec | None:
    """Pick a chart from the first column (x) and the first numeric column after it (y).

    No chart for a scalar or a single row, for null values, or for too many categories.
    """
    if len(result.rows) < 2 or len(result.columns) < 2:
        return None
    x_values = _column(result, 0)
    y_index = next(
        (
            i
            for i in range(1, len(result.columns))
            if all(_is_number(v) for v in _column(result, i))
        ),
        None,
    )
    if y_index is None or any(v is None for v in x_values):
        return None
    x, y = result.columns[0], result.columns[y_index]
    if all(isinstance(v, date | datetime) for v in x_values):
        return ChartSpec(ChartKind.LINE, x, y)
    if all(isinstance(v, int) and not isinstance(v, bool) for v in x_values) and _PERIOD_NAME.match(
        x
    ):
        return ChartSpec(ChartKind.LINE, x, y)
    if all(isinstance(v, str) for v in x_values) and len(x_values) <= MAX_CATEGORIES:
        return ChartSpec(ChartKind.BAR, x, y)
    return None
