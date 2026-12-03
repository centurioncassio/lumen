"""Run the eval set through the chat and compare each result with the reference SQL's.

Execution accuracy: the chat's result matches the reference result. Matching ignores row
order, column order, column names and extra columns: the row count must be equal and every
reference column must equal (as a multiset of normalized values) a distinct chat column.
"""

import json
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import duckdb

from lumen.chat.guard import validate_select
from lumen.chat.service import AnswerStatus, ChatService

DEFAULT_EVAL_SET: Final = Path("evals/chat_eval_v1.json")
_SIGNIFICANT_DIGITS: Final = 10


@dataclass(frozen=True)
class EvalQuestion:
    id: str
    question: str
    sql: str


@dataclass(frozen=True)
class QuestionOutcome:
    id: str
    status: str
    correct: bool
    latency_s: float
    sql: str | None


@dataclass(frozen=True)
class EvalReport:
    provider: str
    total: int
    execution_accuracy: float
    valid_sql_rate: float
    could_not_answer_rate: float
    mean_latency_s: float
    outcomes: list[QuestionOutcome]


def load_eval_set(path: Path = DEFAULT_EVAL_SET) -> list[EvalQuestion]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [EvalQuestion(**q) for q in data["questions"]]


def _normalize(value: Any) -> Any:
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, datetime) and value.time() == datetime.min.time():
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, int | float | Decimal):
        return format(float(value), f".{_SIGNIFICANT_DIGITS}g")
    return str(value)


def results_match(
    reference: Sequence[tuple[Any, ...]], predicted: Sequence[tuple[Any, ...]]
) -> bool:
    if len(reference) != len(predicted):
        return False
    if not reference:
        return True
    ref_columns = [
        Counter(_normalize(row[i]) for row in reference) for i in range(len(reference[0]))
    ]
    pred_columns = [
        Counter(_normalize(row[i]) for row in predicted) for i in range(len(predicted[0]))
    ]
    unused = list(range(len(pred_columns)))
    for ref_column in ref_columns:
        match = next((j for j in unused if pred_columns[j] == ref_column), None)
        if match is None:
            return False
        unused.remove(match)
    return True


def run_eval(
    service: ChatService,
    connection: duckdb.DuckDBPyConnection,
    questions: Sequence[EvalQuestion],
    provider_name: str,
    *,
    clock: Callable[[], float] = time.perf_counter,
) -> EvalReport:
    outcomes: list[QuestionOutcome] = []
    for q in questions:
        reference = connection.execute(validate_select(q.sql)).fetchall()
        started = clock()
        answer = service.ask(q.question)
        latency = clock() - started
        correct = (
            answer.status is AnswerStatus.ANSWERED
            and answer.result is not None
            and not answer.result.truncated
            and results_match(reference, answer.result.rows)
        )
        outcomes.append(QuestionOutcome(q.id, answer.status.value, correct, latency, answer.sql))
    total = len(outcomes)

    def rate(predicate: Callable[[QuestionOutcome], bool]) -> float:
        return sum(1 for o in outcomes if predicate(o)) / total if total else 0.0

    return EvalReport(
        provider=provider_name,
        total=total,
        execution_accuracy=rate(lambda o: o.correct),
        valid_sql_rate=rate(lambda o: o.status == AnswerStatus.ANSWERED),
        could_not_answer_rate=rate(lambda o: o.status != AnswerStatus.ANSWERED),
        mean_latency_s=sum(o.latency_s for o in outcomes) / total if total else 0.0,
        outcomes=outcomes,
    )


def markdown_row(report: EvalReport, run_date: date) -> str:
    return (
        f"| {run_date.isoformat()} | {report.provider} | {report.total} "
        f"| {report.execution_accuracy:.0%} | {report.valid_sql_rate:.0%} "
        f"| {report.could_not_answer_rate:.0%} | {report.mean_latency_s:.1f} s |"
    )


MARKDOWN_HEADER: Final = (
    "| Data | Provedor/modelo | Perguntas | Execution accuracy | SQL válida "
    '| "Não consegui" | Latência média |\n|---|---|---|---|---|---|---|'
)


def save_report(report: EvalReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(asdict(report), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
