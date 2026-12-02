"""Delay x review analysis: known values on a hand-built table, and the sample vs. raw."""

import math
import statistics
from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest

from lumen.analysis.__main__ import to_markdown
from lumen.analysis.delay_review import BANDS, Z_95, analyze
from lumen.settings import open_readonly

# (delivery_delay_days, review_score); None delay = not delivered.
ROWS = [
    (-3, 5),
    (0, 4),
    (-1, 5),
    (2, 3),
    (3, 2),
    (5, 1),
    (6, 2),
    (10, 1),
    (12, 2),
    (20, 1),
    (30, 2),
    (None, 1),
    (1, None),
]


@pytest.fixture
def known() -> Iterator[duckdb.DuckDBPyConnection]:
    connection = duckdb.connect()
    connection.execute("CREATE SCHEMA marts")
    connection.execute("CREATE TABLE marts.fct_orders (delivery_delay_days INT, review_score INT)")
    connection.executemany("INSERT INTO marts.fct_orders VALUES (?, ?)", ROWS)
    yield connection
    connection.close()


def _scores(low: int | None, high: int | None) -> list[int]:
    return [
        s
        for d, s in ROWS
        if d is not None
        and s is not None
        and (low is None or d >= low)
        and (high is None or d <= high)
    ]


def test_bands_match_hand_computation(known: duckdb.DuckDBPyConnection) -> None:
    result = analyze(known)

    for band, (label, low, high) in zip(result.bands, BANDS, strict=True):
        scores = _scores(low, high)
        half = Z_95 * statistics.stdev(scores) / math.sqrt(len(scores))
        assert band.label == label
        assert band.orders == len(scores)
        assert band.mean_score == pytest.approx(statistics.mean(scores))
        assert (band.ci_low, band.ci_high) == pytest.approx(
            (statistics.mean(scores) - half, statistics.mean(scores) + half)
        )
        assert band.low_score_share == pytest.approx(sum(s <= 2 for s in scores) / len(scores))
    assert result.orders == 11
    assert result.excluded_undelivered == 1


def test_welch_comparison_matches_hand_computation(known: duckdb.DuckDBPyConnection) -> None:
    on_time, late = _scores(None, 0), _scores(1, None)
    difference = statistics.mean(on_time) - statistics.mean(late)
    error = math.sqrt(
        statistics.variance(on_time) / len(on_time) + statistics.variance(late) / len(late)
    )

    c = analyze(known).comparison

    assert c.difference == pytest.approx(difference)
    assert c.z == pytest.approx(difference / error)
    assert (c.ci_low, c.ci_high) == pytest.approx(
        (difference - Z_95 * error, difference + Z_95 * error)
    )
    assert c.p_value == pytest.approx(math.erfc(abs(difference / error) / math.sqrt(2)))


def test_sample_bands_cover_every_delivered_reviewed_order(sample_marts_db: Path) -> None:
    with open_readonly(sample_marts_db) as connection:
        result = analyze(connection)
        row = connection.execute(
            "SELECT count(*) FROM marts.fct_orders "
            "WHERE review_score IS NOT NULL AND delivered_to_customer_at IS NOT NULL"
        ).fetchone()
    assert row is not None
    assert sum(b.orders for b in result.bands) == result.orders == row[0]
    assert result.comparison.difference > 0


def test_markdown_report_lists_every_band(known: duckdb.DuckDBPyConnection) -> None:
    report = to_markdown(analyze(known))

    assert all(label in report for label, _, _ in BANDS)
    assert "IC 95%" in report
