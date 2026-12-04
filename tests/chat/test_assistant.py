"""Conversational assistant with a fake LLM: tools, grounding, follow-ups and failures."""

import json
from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest

from lumen.chat.assistant import (
    AI_RATE_LIMITED,
    AI_UNAVAILABLE,
    COULD_NOT_ANSWER,
    ChatAssistant,
    ReplyStatus,
)
from lumen.chat.tools import SQL_TOOL
from lumen.kpis.overview import summary
from lumen.llm.conversation import AssistantTurn, ToolCall
from lumen.llm.fake import FakeLLMProvider
from lumen.llm.provider import LLMError, RateLimitError
from lumen.settings import open_readonly


@pytest.fixture
def connection(sample_marts_db: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    with open_readonly(sample_marts_db) as conn:
        yield conn


def _pt(value: float) -> str:
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def test_business_summary_uses_kpi_tool_and_validated_numbers(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    expected = summary(connection)
    revenue = _pt(float(expected.revenue))
    fake = FakeLLMProvider(
        turns=[
            AssistantTurn(tool_calls=(ToolCall("resumo_do_negocio", {}),)),
            AssistantTurn(text=f"A loja faturou R$ {revenue} em {expected.orders} pedidos."),
        ]
    )

    reply = ChatAssistant(fake, connection).respond([], "Me resume a situação da empresa")

    assert reply.status is ReplyStatus.ANSWERED
    assert [r.call.name for r in reply.runs] == ["resumo_do_negocio"]
    tool_result = json.loads(reply.runs[0].result)
    assert tool_result["receita"] == float(expected.revenue)
    assert reply.history[-1].text == reply.text


def test_fan_out_number_is_never_shown(connection: duckdb.DuckDBPyConnection) -> None:
    """Regression of the bug in ADR-0014, end to end: the model sums order_value after
    joining items through the SQL fallback. The tool refuses the query, so the inflated
    total never reaches the answer; the model then uses the validated KPI tool."""
    fan_out_sql = (
        "SELECT sum(o.order_value) AS receita FROM marts.fct_orders o "
        "JOIN marts.fct_order_items i ON i.order_id = o.order_id"
    )
    inflated = connection.execute(fan_out_sql).fetchone()
    assert inflated is not None
    correct = summary(connection).revenue
    assert inflated[0] != correct  # the sample reproduces the fan-out
    fake = FakeLLMProvider(
        turns=[
            AssistantTurn(tool_calls=(ToolCall(SQL_TOOL, {"sql": fan_out_sql}),)),
            AssistantTurn(text=f"A receita total foi R$ {_pt(float(inflated[0]))}."),
            AssistantTurn(tool_calls=(ToolCall("resumo_do_negocio", {}),)),
            AssistantTurn(text=f"A receita total foi R$ {_pt(float(correct))}."),
        ]
    )

    reply = ChatAssistant(fake, connection).respond([], "Qual a receita total?")

    assert "erro" in json.loads(reply.runs[0].result)
    assert reply.status is ReplyStatus.ANSWERED
    assert _pt(float(correct)) in reply.text
    assert _pt(float(inflated[0])) not in reply.text


def test_persistent_ungrounded_answer_is_refused(connection: duckdb.DuckDBPyConnection) -> None:
    invented = _pt(float(summary(connection).revenue) * 1.28)
    fake = FakeLLMProvider(
        turns=[
            AssistantTurn(text=f"A receita total foi R$ {invented}."),
            AssistantTurn(text=f"Corrigindo: a receita total foi R$ {invented}."),
        ]
    )

    reply = ChatAssistant(fake, connection).respond([], "Qual a receita total?")

    assert reply.status is ReplyStatus.FAILED and reply.text == COULD_NOT_ANSWER
    assert [m.text for m in reply.history] == ["Qual a receita total?"]


def test_ungrounded_answer_gets_one_rewrite_and_history_stays_clean(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    orders = summary(connection).orders
    fake = FakeLLMProvider(
        turns=[
            AssistantTurn(tool_calls=(ToolCall("resumo_do_negocio", {}),)),
            AssistantTurn(text="Foram 999999 pedidos."),
            AssistantTurn(text=f"Foram {orders} pedidos."),
        ]
    )

    reply = ChatAssistant(fake, connection).respond([], "Quantos pedidos?")

    assert reply.status is ReplyStatus.ANSWERED and str(orders) in reply.text
    assert "999999" in fake.conversations[2][-2].text  # the model saw its rejected answer
    assert all("999999" not in m.text for m in reply.history)


def test_follow_up_receives_previous_turns(connection: duckdb.DuckDBPyConnection) -> None:
    fake = FakeLLMProvider(
        turns=[AssistantTurn(text="Olá! Como posso ajudar?"), AssistantTurn(text="Claro.")]
    )
    assistant = ChatAssistant(fake, connection)

    first = assistant.respond([], "oi")
    assistant.respond(first.history, "e em 2018?")

    sent = fake.conversations[1]
    assert [m.text for m in sent if m.role == "user"] == ["oi", "e em 2018?"]


def test_sql_fallback_is_reported_for_audit(connection: duckdb.DuckDBPyConnection) -> None:
    sql = "SELECT count(*) AS vendedores FROM marts.dim_seller"
    row = connection.execute(sql).fetchone()
    assert row is not None
    fake = FakeLLMProvider(
        turns=[
            AssistantTurn(tool_calls=(ToolCall(SQL_TOOL, {"sql": sql}),)),
            AssistantTurn(text=f"Há {row[0]} vendedores."),
        ]
    )

    reply = ChatAssistant(fake, connection).respond([], "Quantos vendedores?")

    assert reply.status is ReplyStatus.ANSWERED
    assert reply.runs[0].sql == sql


def test_llm_failure_is_reported(connection: duckdb.DuckDBPyConnection) -> None:
    class Down(FakeLLMProvider):
        def converse(self, *args: object, **kwargs: object) -> AssistantTurn:
            raise LLMError("503 internal detail")

    reply = ChatAssistant(Down(), connection).respond([], "oi")

    assert reply.status is ReplyStatus.FAILED and reply.text == AI_UNAVAILABLE
    assert "internal detail" not in reply.text


def test_rate_limit_is_reported_as_such(connection: duckdb.DuckDBPyConnection) -> None:
    class Exhausted(FakeLLMProvider):
        def converse(self, *args: object, **kwargs: object) -> AssistantTurn:
            raise RateLimitError("429 RESOURCE_EXHAUSTED {raw body}")

    reply = ChatAssistant(Exhausted(), connection).respond([], "oi")

    assert reply.status is ReplyStatus.FAILED and reply.text == AI_RATE_LIMITED


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("resumo_do_negocio", {"inicio": "2017-01-01", "ajuste": 98765432}),
        ("resumo_do_negocio", {"98765432": 1}),
        ("resumo_do_negocio", {"inicio": "98765432"}),
        ("top_categorias", {"limite": "98765432"}),
        ("top_categorias", {"limite": 98765432}),
        ("receita_por_estado", {"ordenar_por": "98765432"}),
        (SQL_TOOL, {"sql": "SELECT 98765432 FROM raw.olist_orders_dataset"}),
    ],
)
def test_number_from_a_failed_tool_call_is_not_a_source(
    connection: duckdb.DuckDBPyConnection, name: str, args: dict[str, object]
) -> None:
    invented = "98.765.432"
    fake = FakeLLMProvider(
        turns=[
            AssistantTurn(tool_calls=(ToolCall(name, args),)),
            AssistantTurn(text=f"A receita de 2017 foi R$ {invented}."),
            AssistantTurn(text=f"Corrigindo: a receita de 2017 foi R$ {invented}."),
        ]
    )

    reply = ChatAssistant(fake, connection).respond([], "Qual a receita de 2017?")

    assert "erro" in json.loads(reply.runs[0].result)
    assert reply.status is ReplyStatus.FAILED and reply.text == COULD_NOT_ANSWER
