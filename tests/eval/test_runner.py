"""Eval runner with a fake LLM on the sample marts: metrics, matching and the eval set."""

import json
from collections.abc import Iterator
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from lumen.chat.guard import validate_select
from lumen.chat.service import ChatService
from lumen.eval.runner import (
    DEFAULT_EVAL_SET,
    EvalQuestion,
    load_eval_set,
    markdown_row,
    results_match,
    run_eval,
    save_report,
)
from lumen.llm.fake import FakeLLMProvider
from lumen.settings import open_readonly


@pytest.fixture
def connection(sample_marts_db: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    with open_readonly(sample_marts_db) as conn:
        yield conn


def test_eval_set_is_versioned_with_30_to_50_unique_questions() -> None:
    questions = load_eval_set()

    assert 30 <= len(questions) <= 50
    assert len({q.id for q in questions}) == len(questions)
    assert len({q.question for q in questions}) == len(questions)


def test_every_reference_sql_is_safe_and_runs(connection: duckdb.DuckDBPyConnection) -> None:
    for q in load_eval_set():
        connection.execute(validate_select(q.sql)).fetchall()


@pytest.mark.parametrize(
    ("reference", "predicted"),
    [
        ([(1, Decimal("10.50"))], [(Decimal("10.5"), 1)]),  # column order, Decimal scale
        ([(1,), (2,)], [(2,), (1,)]),  # row order
        ([("SP", 3)], [("SP", 3, "extra")]),  # extra column
        ([("a", 1, 1), ("b", 2, 2)], [("a", 1, 1), ("b", 2, 2)]),  # duplicate columns
        ([(datetime(2017, 11, 1),)], [(date(2017, 11, 1),)]),  # midnight timestamp vs date
        ([(0.1 + 0.2,)], [(0.3,)]),  # float noise
        ([], []),
    ],
)
def test_results_match(
    reference: list[tuple[object, ...]], predicted: list[tuple[object, ...]]
) -> None:
    assert results_match(reference, predicted)


@pytest.mark.parametrize(
    ("reference", "predicted"),
    [
        ([(1,)], [(1,), (2,)]),  # row count
        ([(Decimal("10.50"),)], [(Decimal("10.51"),)]),  # one cent off
        ([("SP", 3)], [("SP",)]),  # missing column
        ([(1, 1)], [(1, 2)]),  # one predicted column cannot match two reference columns
        ([("SP", 1), ("RJ", 2)], [("SP", 2), ("RJ", 1)]),  # same columns, rows re-paired
        ([("SP", 1, 1), ("RJ", 2, 2)], [("SP", 2, 1), ("RJ", 1, 2)]),  # needs the right mapping
    ],
)
def test_results_mismatch(
    reference: list[tuple[object, ...]], predicted: list[tuple[object, ...]]
) -> None:
    assert not results_match(reference, predicted)


def test_run_eval_metrics(connection: duckdb.DuckDBPyConnection, tmp_path: Path) -> None:
    questions = [
        EvalQuestion("certa", "Quantos pedidos?", "SELECT count(*) FROM marts.fct_orders"),
        EvalQuestion(
            "errada",
            "Quantos cancelados?",
            "SELECT count(*) FROM marts.fct_orders WHERE order_status = 'canceled'",
        ),
        EvalQuestion("falha", "Pergunta impossível", "SELECT 1"),
    ]
    fake = FakeLLMProvider(
        responses=[
            "```sql\nSELECT count(*) AS n FROM marts.fct_orders\n```",
            "```sql\nSELECT count(*) + 1 FROM marts.fct_orders"
            " WHERE order_status = 'canceled'\n```",
            "DROP TABLE marts.fct_orders",
            "DELETE FROM marts.fct_orders",
        ]
    )
    ticks = iter([0.0, 1.0, 10.0, 12.0, 20.0, 23.0])

    report = run_eval(
        ChatService(fake, connection), connection, questions, "fake", clock=lambda: next(ticks)
    )

    assert [o.correct for o in report.outcomes] == [True, False, False]
    assert report.execution_accuracy == pytest.approx(1 / 3)
    assert report.valid_sql_rate == pytest.approx(2 / 3)
    assert report.could_not_answer_rate == pytest.approx(1 / 3)
    assert report.mean_latency_s == pytest.approx(2.0)
    assert (
        markdown_row(report, date(2026, 12, 3))
        == "| 2026-12-03 | fake | 3 | 33% | 67% | 33% | 2.0 s |"
    )

    out = tmp_path / "r.json"
    save_report(report, out)
    assert json.loads(out.read_text(encoding="utf-8"))["outcomes"][2]["status"] == "failed"


def test_default_eval_set_path_is_versioned() -> None:
    assert DEFAULT_EVAL_SET.exists()
