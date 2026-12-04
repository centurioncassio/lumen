"""Chat tools on the sample marts: KPI tools mirror lumen.kpis; SQL tool keeps the guard."""

import json
from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest

from lumen.chat.tools import SQL_TOOL, ChatTools
from lumen.kpis.overview import summary, top_categories
from lumen.llm.conversation import ToolCall
from lumen.settings import open_readonly


@pytest.fixture
def tools(sample_marts_db: Path) -> Iterator[ChatTools]:
    with open_readonly(sample_marts_db) as conn:
        yield ChatTools(conn)


@pytest.fixture
def connection(sample_marts_db: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    with open_readonly(sample_marts_db) as conn:
        yield conn


def _run(tools: ChatTools, name: str, **args: object) -> object:
    return json.loads(tools.run(ToolCall(name, dict(args))).result)


def test_summary_tool_matches_kpis(tools: ChatTools, connection: duckdb.DuckDBPyConnection) -> None:
    out = _run(tools, "resumo_do_negocio")
    expected = summary(connection)

    assert isinstance(out, dict)
    assert out["receita"] == float(expected.revenue)
    assert out["pedidos"] == expected.orders
    assert out["ticket_medio"] == float(expected.average_ticket or 0)
    assert out["pedidos_atrasados"] == expected.late


def test_period_and_limit_are_applied(tools: ChatTools) -> None:
    all_time = _run(tools, "receita_mensal")
    one_year = _run(tools, "receita_mensal", inicio="2017-01-01", fim="2017-12-31")
    top2 = _run(tools, "top_categorias", limite=2)

    assert isinstance(all_time, list) and isinstance(one_year, list) and isinstance(top2, list)
    assert all(m["mes"].startswith("2017") for m in one_year)
    assert len(one_year) < len(all_time)
    assert len(top2) == 2


def test_categories_tool_matches_kpis(
    tools: ChatTools, connection: duckdb.DuckDBPyConnection
) -> None:
    out = _run(tools, "top_categorias", limite=3)

    assert isinstance(out, list)
    assert [c["categoria"] for c in out] == [g.name for g in top_categories(connection, limit=3)]


def test_sql_tool_runs_select_and_reports_sql(tools: ChatTools) -> None:
    run = tools.run(ToolCall(SQL_TOOL, {"sql": "SELECT count(*) AS n FROM marts.fct_orders"}))

    out = json.loads(run.result)
    assert out["colunas"] == ["n"] and out["total_linhas"] == 1
    assert run.sql == "SELECT count(*) AS n FROM marts.fct_orders"


@pytest.mark.parametrize(
    "args",
    [
        {"sql": "DROP TABLE marts.fct_orders"},
        {"sql": "SELECT 1; DELETE FROM marts.fct_orders"},
        {"sql": "SELECT * FROM raw.orders"},
    ],
)
def test_sql_tool_rejects_unsafe_sql_as_error_result(
    tools: ChatTools, args: dict[str, str]
) -> None:
    out = json.loads(tools.run(ToolCall(SQL_TOOL, args)).result)

    assert "erro" in out


def test_fan_out_sum_is_refused_but_item_sums_are_fine(tools: ChatTools) -> None:
    join = "FROM marts.fct_orders o JOIN marts.fct_order_items i USING (order_id)"
    fan_out = f"SELECT sum(o.order_value) {join}"
    unqualified = f"SELECT avg(payment_value) {join}"
    items = f"SELECT sum(i.price + i.freight_value) {join}"

    refused = json.loads(tools.run(ToolCall(SQL_TOOL, {"sql": fan_out})).result)
    assert "inflado" in refused["erro"]
    assert "erro" in json.loads(tools.run(ToolCall(SQL_TOOL, {"sql": unqualified})).result)
    assert "erro" not in json.loads(tools.run(ToolCall(SQL_TOOL, {"sql": items})).result)


@pytest.mark.parametrize(
    "sql",
    [
        # items aggregated per order first, then joined 1:1: the correct pattern
        "WITH it AS (SELECT order_id, count(*) AS n FROM marts.fct_order_items GROUP BY 1) "
        "SELECT sum(o.order_value) FROM marts.fct_orders o JOIN it USING (order_id)",
        # separate scalar subqueries
        "SELECT (SELECT sum(order_value) FROM marts.fct_orders) AS r, "
        "(SELECT count(*) FROM marts.fct_order_items) AS n",
    ],
)
def test_correct_queries_are_not_refused(tools: ChatTools, sql: str) -> None:
    assert "erro" not in json.loads(tools.run(ToolCall(SQL_TOOL, {"sql": sql})).result)


def test_fan_out_through_plain_cte_is_refused(tools: ChatTools) -> None:
    sql = (
        "WITH o AS (SELECT * FROM marts.fct_orders) "
        "SELECT sum(o.order_value) FROM o JOIN marts.fct_order_items i USING (order_id)"
    )

    assert "inflado" in json.loads(tools.run(ToolCall(SQL_TOOL, {"sql": sql})).result)["erro"]


def test_wrong_argument_types_are_error_results(tools: ChatTools) -> None:
    assert "erro" in json.loads(tools.run(ToolCall("resumo_do_negocio", {"inicio": 123})).result)
    assert "erro" in json.loads(tools.run(ToolCall("top_categorias", {"limite": [1]})).result)


def test_bad_arguments_and_unknown_tool_are_error_results(tools: ChatTools) -> None:
    assert "erro" in json.loads(
        tools.run(ToolCall("resumo_do_negocio", {"inicio": "ontem"})).result
    )
    assert "erro" in json.loads(tools.run(ToolCall("apagar_tudo", {})).result)


def test_states_can_be_ranked_by_average_ticket(
    tools: ChatTools, connection: duckdb.DuckDBPyConnection
) -> None:
    expected = connection.execute(
        "SELECT c.customer_state, round(sum(o.order_value) / count(*), 2) FROM marts.fct_orders o "
        "JOIN marts.dim_customer c USING (customer_id) "
        "WHERE o.order_status NOT IN ('canceled', 'unavailable') "
        "GROUP BY 1 ORDER BY sum(o.order_value) / count(*) DESC LIMIT 1"
    ).fetchone()
    assert expected is not None

    out = _run(tools, "receita_por_estado", ordenar_por="ticket_medio", limite=1)

    assert isinstance(out, list)
    assert len(out) == 1
    assert out[0]["estado"] == expected[0]
    assert out[0]["ticket_medio"] == float(expected[1])
    by_revenue = _run(tools, "receita_por_estado")
    assert isinstance(by_revenue, list)
    revenues = [r["receita"] for r in by_revenue]
    assert revenues == sorted(revenues, reverse=True)


def test_unknown_state_order_is_an_error_result(tools: ChatTools) -> None:
    out = _run(tools, "receita_por_estado", ordenar_por="nota")
    assert isinstance(out, dict)
    assert "ordenar_por" in out["erro"]


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("resumo_do_negocio", {"inicio": "2017-01-01", "ajuste": 98765432}),
        ("top_categorias", {"limite": 0}),
        ("top_categorias", {"limite": 101}),
        ("top_categorias", {"limite": 2.5}),
        ("top_categorias", {"limite": True}),
        ("receita_por_estado", {"ordenar_por": "lucro"}),
        (SQL_TOOL, {}),
    ],
)
def test_arguments_outside_the_declared_parameters_are_rejected(
    tools: ChatTools, name: str, args: dict[str, object]
) -> None:
    assert "erro" in json.loads(tools.run(ToolCall(name, args)).result)


def test_integer_sent_as_float_is_accepted(tools: ChatTools) -> None:
    # Gemini sends JSON numbers as floats.
    call = ToolCall("top_categorias", {"limite": 2.0})

    assert tools.argument_error(call) is None
    out = json.loads(tools.run(call).result)
    assert isinstance(out, list) and len(out) == 2
