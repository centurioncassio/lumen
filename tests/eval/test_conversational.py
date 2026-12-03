"""Conversational eval scoring and runs with fake chats: no network."""

from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from lumen.eval.conversational import (
    DEFAULT_SET,
    Answerer,
    Conversation,
    Turn,
    load_set,
    new_chat,
    old_chat,
    reference_values,
    run_chat,
    score_turn,
)
from lumen.llm.conversation import AssistantTurn
from lumen.llm.fake import FakeLLMProvider
from lumen.settings import open_readonly

KPIS = {Decimal("15735527.03"), Decimal("98207")}


@pytest.fixture
def connection(sample_marts_db: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    with open_readonly(sample_marts_db) as conn:
        yield conn


def test_right_answer_accepts_rounded_and_scaled_numbers() -> None:
    outcome = score_turn(
        "c",
        "Como está a empresa?",
        True,
        "A loja faturou R$ 15,7 milhões em 98.207 pedidos.",
        [Decimal("15735527.03"), 98207],
        KPIS,
        0.0,
    )
    assert outcome.right
    assert (outcome.cited, outcome.checked) == (2, 2)


def test_wrong_number_is_cited_but_not_checked() -> None:
    """The fan-out total of ADR-0014 does not match any KPI or reference value."""
    outcome = score_turn(
        "c",
        "Qual a receita?",
        True,
        "A receita foi R$ 20.152.630,23.",
        [Decimal("15735527.03")],
        KPIS,
        0.0,
    )
    assert not outcome.right
    assert (outcome.cited, outcome.checked) == (1, 0)


def test_text_values_and_unanswered_turns() -> None:
    assert score_turn("c", "q", True, "É a Paraíba (PB).", ["PB"], KPIS, 0.0).right
    assert not score_turn("c", "q", True, "É SP.", ["PB"], KPIS, 0.0).right
    failed = score_turn("c", "q", False, "PB", ["PB"], KPIS, 0.0)
    assert not failed.right
    assert failed.cited == 0


def test_shipped_set_loads_and_every_reference_runs(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    conversations = load_set(DEFAULT_SET)
    assert len(conversations) >= 5
    assert any(len(c.turns) > 1 for c in conversations)
    for conversation in conversations:
        for turn in conversation.turns:
            reference_values(connection, turn.sql)


def test_each_conversation_starts_fresh_and_rates_are_computed(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    conversations = [
        Conversation("a", [Turn("primeira", "SELECT 1000"), Turn("segunda", "SELECT 2000")]),
        Conversation("b", [Turn("terceira", "SELECT 3000")]),
    ]
    started: list[list[str]] = []

    def new_answerer() -> Answerer:
        asked: list[str] = []
        started.append(asked)

        def answer(question: str) -> tuple[bool, str]:
            asked.append(question)
            return question != "terceira", "Foram 1.000." if question == "primeira" else "x"

        return answer

    report = run_chat("teste", "fake", new_answerer, connection, conversations)

    assert started == [["primeira", "segunda"], ["terceira"]]
    assert report.turns == 3
    assert report.right_rate == pytest.approx(1 / 3)
    assert report.could_not_answer_rate == pytest.approx(1 / 3)
    assert report.checked_rate == 1.0


def test_new_chat_keeps_history_and_old_chat_shows_table(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    fake = FakeLLMProvider(
        turns=[AssistantTurn(text="Olá!"), AssistantTurn(text="Claro.")],
    )
    answer = new_chat(fake, connection)
    assert answer("oi") == (True, "Olá!")
    assert answer("e depois?") == (True, "Claro.")
    assert [m.text for m in fake.conversations[1] if m.role == "user"] == ["oi", "e depois?"]

    old = FakeLLMProvider(
        responses=["SELECT count(*) AS vendedores FROM marts.dim_seller", "Há vendedores."]
    )
    answered, text = old_chat(old, connection)("Quantos vendedores?")
    assert answered
    assert text.startswith("Há vendedores.")
    assert "vendedores" in text.split("\n\n", 1)[1]
