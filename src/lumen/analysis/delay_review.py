"""How much late delivery lowers the review score (ADR-0008, issue #39).

Population: delivered orders that have a review. Scores are compared by delay band with
95% confidence intervals (normal approximation) and a Welch test between on-time and late
orders. This measures association, not causation.
"""

import math
from dataclasses import dataclass
from typing import Final

import duckdb

# (label, min delay days inclusive, max inclusive); None = open bound.
BANDS: Final[tuple[tuple[str, int | None, int | None], ...]] = (
    ("No prazo ou antes", None, 0),
    ("1-3 dias de atraso", 1, 3),
    ("4-7 dias de atraso", 4, 7),
    ("8-14 dias de atraso", 8, 14),
    ("15+ dias de atraso", 15, None),
)
Z_95: Final = 1.959963984540054


@dataclass(frozen=True)
class Band:
    label: str
    orders: int
    mean_score: float
    ci_low: float
    ci_high: float
    low_score_share: float  # share of 1-2 star reviews


@dataclass(frozen=True)
class Comparison:
    on_time_mean: float
    late_mean: float
    difference: float  # on time minus late
    ci_low: float
    ci_high: float
    z: float
    p_value: float


@dataclass(frozen=True)
class DelayReviewResult:
    bands: list[Band]
    comparison: Comparison
    orders: int
    excluded_undelivered: int


@dataclass(frozen=True)
class _Stats:
    n: int
    mean: float
    variance: float  # sample variance
    low_score_share: float


def _stats(connection: duckdb.DuckDBPyConnection, low: int | None, high: int | None) -> _Stats:
    row = connection.execute(
        """
        SELECT count(*), avg(review_score), var_samp(review_score),
               avg((review_score <= 2)::INT)
        FROM marts.fct_orders
        WHERE review_score IS NOT NULL AND delivery_delay_days IS NOT NULL
          AND (?::INT IS NULL OR delivery_delay_days >= ?)
          AND (?::INT IS NULL OR delivery_delay_days <= ?)
        """,
        [low, low, high, high],
    ).fetchone()
    assert row is not None
    n, mean, variance, low_share = row
    return _Stats(
        n=int(n), mean=float(mean), variance=float(variance), low_score_share=float(low_share)
    )


def _normal_two_sided_p(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2))


def analyze(connection: duckdb.DuckDBPyConnection) -> DelayReviewResult:
    bands = []
    for label, low, high in BANDS:
        stats = _stats(connection, low, high)
        half = Z_95 * math.sqrt(stats.variance / stats.n)
        bands.append(
            Band(
                label=label,
                orders=stats.n,
                mean_score=stats.mean,
                ci_low=stats.mean - half,
                ci_high=stats.mean + half,
                low_score_share=stats.low_score_share,
            )
        )

    on_time, late = _stats(connection, None, 0), _stats(connection, 1, None)
    difference = on_time.mean - late.mean
    standard_error = math.sqrt(on_time.variance / on_time.n + late.variance / late.n)
    z = difference / standard_error

    row = connection.execute(
        "SELECT count(*) FILTER (WHERE delivery_delay_days IS NULL) "
        "FROM marts.fct_orders WHERE review_score IS NOT NULL"
    ).fetchone()
    assert row is not None
    return DelayReviewResult(
        bands=bands,
        comparison=Comparison(
            on_time_mean=on_time.mean,
            late_mean=late.mean,
            difference=difference,
            ci_low=difference - Z_95 * standard_error,
            ci_high=difference + Z_95 * standard_error,
            z=z,
            p_value=_normal_two_sided_p(z),
        ),
        orders=on_time.n + late.n,
        excluded_undelivered=int(row[0]),
    )
