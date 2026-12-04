"""Conversational eval (ADR-0014): the new chat and the old one answer the same conversations.

For each turn, the text shown to the user is checked against reference SQL:
- right answer: every value of the reference result appears in the text (numbers with
  the tolerance of `lumen.chat.grounding`, text values case-insensitively);
- checked numbers: among the numbers the text cites, the share that matches a validated
  KPI (`ChatTools` over the whole period and each year), the reference result or the
  question itself.
The new chat keeps the conversation history; the old one answers each question alone, as
it did. The old chat's text is its explanation plus the result table it showed.

Run on demand (free-tier quota): `uv run python -m lumen.eval.conversational`.
"""

import json
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import duckdb

from lumen.chat.assistant import ChatAssistant, ReplyStatus
from lumen.chat.explain import explain_result, summarize_result
from lumen.chat.grounding import SMALL_INTEGER_MAX, cited_numbers, source_numbers
from lumen.chat.guard import validate_select
from lumen.chat.service import AnswerStatus, ChatService
from lumen.chat.tools import ChatTools
from lumen.llm.conversation import Message, ToolCall
from lumen.llm.provider import LLMProvider

DEFAULT_SET: Final = Path("evals/chat_eval_conversational_v1.json")
_YEARS: Final = (2016, 2017, 2018)


@dataclass(frozen=True)
class Turn:
    question: str
    sql: str


@dataclass(frozen=True)
class Conversation:
    id: str
    turns: list[Turn]


@dataclass(frozen=True)
class TurnOutcome:
    conversation: str
    question: str
    answered: bool
    right: bool
    cited: int
    checked: int
    latency_s: float
    text: str


@dataclass(frozen=True)
class ChatReport:
    chat: str
    provider: str
    turns: int
    right_rate: float
    checked_rate: float
    could_not_answer_rate: float
    mean_latency_s: float
    outcomes: list[TurnOutcome]


# Answers the next question of one conversation; returns (answered, text shown).
Answerer = Callable[[str], tuple[bool, str]]


def load_set(path: Path = DEFAULT_SET) -> list[Conversation]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [Conversation(c["id"], [Turn(**t) for t in c["turns"]]) for c in data["conversations"]]


def kpi_numbers(connection: duckdb.DuckDBPyConnection) -> set[Decimal]:
    """Every number the KPI tools return for the whole period and for each year."""
    tools = ChatTools(connection)
    periods: list[dict[str, Any]] = [{}]  # Any: DuckDB cell/JSON
    periods += [{"inicio": f"{y}-01-01", "fim": f"{y}-12-31"} for y in _YEARS]
    results: list[str] = []
    for period in periods:
        for name, extra in (
            ("resumo_do_negocio", {}),
            ("receita_mensal", {}),
            ("top_categorias", {"limite": 100}),
            ("receita_por_estado", {"limite": 30}),
        ):
            results.append(tools.run(ToolCall(name, {**period, **extra})).result)
    return source_numbers(results, [])


def reference_values(
    connection: duckdb.DuckDBPyConnection, sql: str
) -> list[Any]:  # Any: DuckDB cell/JSON
    rows = connection.execute(validate_select(sql)).fetchall()
    return [value for row in rows for value in row if value is not None]


def _cites(text: str, value: Any) -> bool:  # Any: DuckDB cell/JSON
    if isinstance(value, str):
        return value.lower() in text.lower()
    number = Decimal(str(value))
    if number == number.to_integral_value() and 0 <= number <= SMALL_INTEGER_MAX:
        return True  # small integers are not checked (see lumen.chat.grounding)
    return any(ok for _, ok in cited_numbers(text, {number}))


def score_turn(
    conversation: str,
    question: str,
    answered: bool,
    text: str,
    reference: Sequence[Any],  # Any: DuckDB cell/JSON
    kpis: set[Decimal],
    latency_s: float,
) -> TurnOutcome:
    numeric = [v for v in reference if not isinstance(v, str)]
    sources = kpis | source_numbers([json.dumps([str(v) for v in numeric])], [question])
    cited = cited_numbers(text, sources) if answered else []
    right = answered and all(_cites(text, v) for v in reference)
    return TurnOutcome(
        conversation,
        question,
        answered,
        right,
        len(cited),
        sum(1 for _, ok in cited if ok),
        latency_s,
        text,
    )


def run_chat(
    chat: str,
    provider_name: str,
    new_answerer: Callable[[], Answerer],
    connection: duckdb.DuckDBPyConnection,
    conversations: Sequence[Conversation],
    *,
    clock: Callable[[], float] = time.perf_counter,
) -> ChatReport:
    """`new_answerer()` starts a fresh conversation for each entry of `conversations`."""
    kpis = kpi_numbers(connection)
    outcomes: list[TurnOutcome] = []
    for conversation in conversations:
        answer = new_answerer()
        for turn in conversation.turns:
            reference = reference_values(connection, turn.sql)
            started = clock()
            answered, text = answer(turn.question)
            latency = clock() - started
            outcomes.append(
                score_turn(conversation.id, turn.question, answered, text, reference, kpis, latency)
            )
    total = len(outcomes)
    cited = sum(o.cited for o in outcomes)
    return ChatReport(
        chat=chat,
        provider=provider_name,
        turns=total,
        right_rate=sum(o.right for o in outcomes) / total if total else 0.0,
        checked_rate=sum(o.checked for o in outcomes) / cited if cited else 0.0,
        could_not_answer_rate=sum(not o.answered for o in outcomes) / total if total else 0.0,
        mean_latency_s=sum(o.latency_s for o in outcomes) / total if total else 0.0,
        outcomes=outcomes,
    )


def new_chat(provider: LLMProvider, connection: duckdb.DuckDBPyConnection) -> Answerer:
    assistant = ChatAssistant(provider, connection)
    history: list[Message] = []

    def answer(question: str) -> tuple[bool, str]:
        nonlocal history
        reply = assistant.respond(history, question)
        history = reply.history
        return reply.status is ReplyStatus.ANSWERED, reply.text

    return answer


def old_chat(provider: LLMProvider, connection: duckdb.DuckDBPyConnection) -> Answerer:
    service = ChatService(provider, connection)

    def answer(question: str) -> tuple[bool, str]:
        result = service.ask(question)
        if result.status is not AnswerStatus.ANSWERED or result.result is None:
            return False, result.message or ""
        assert result.sql is not None
        explanation = explain_result(provider, question, result.sql, result.result) or ""
        return True, f"{explanation}\n\n{summarize_result(result.result)}"

    return answer


def markdown_row(report: ChatReport, run_date: date) -> str:
    return (
        f"| {run_date.isoformat()} | {report.chat} | {report.provider} | {report.turns} "
        f"| {report.right_rate:.0%} | {report.checked_rate:.0%} "
        f"| {report.could_not_answer_rate:.0%} | {report.mean_latency_s:.1f} s |"
    )


MARKDOWN_HEADER: Final = (
    "| Data | Chat | Provedor/modelo | Turnos | Resposta certa | Números conferidos "
    '| "Não consegui" | Latência média |\n|---|---|---|---|---|---|---|---|'
)


def main() -> None:
    import os

    from dotenv import load_dotenv

    from lumen.llm.factory import build_provider
    from lumen.settings import duckdb_path, open_readonly

    load_dotenv(Path(".env"))
    provider = build_provider({**os.environ, "LUMEN_LLM_CACHE": "0"})
    connection = open_readonly(duckdb_path())
    conversations = load_set()
    reports = [
        run_chat(
            "novo", provider.name, lambda: new_chat(provider, connection), connection, conversations
        ),
        run_chat(
            "antigo",
            provider.name,
            lambda: old_chat(provider, connection),
            connection,
            conversations,
        ),
    ]
    today = date.today()
    out = Path("evals/results") / (
        f"{today.isoformat()}-conversational-{provider.name.replace(':', '_')}.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps([asdict(r) for r in reports], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # TextIO on CPython
    print(MARKDOWN_HEADER)
    for report in reports:
        print(markdown_row(report, today))
    for report in reports:
        for o in report.outcomes:
            if not o.right:
                print(f"- {report.chat} errou: {o.conversation}: {o.question}")
    print(f"Relatório: {out}")


if __name__ == "__main__":
    main()
