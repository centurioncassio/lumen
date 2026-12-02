"""Chat flow with a fake LLM: answer, self-correction, clarification and honest failure."""

from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from lumen.chat.service import AnswerStatus, ChatService, extract_sql
from lumen.kpis.revenue import monthly_revenue
from lumen.llm.fake import FakeLLMProvider
from lumen.llm.provider import LLMError
from lumen.settings import open_readonly

# What a correct model is expected to write for the acceptance question (ADR-0010 rules).
REVENUE_2017_SQL = """```sql
SELECT d.month_start AS mes, sum(f.order_value) AS receita
FROM marts.fct_orders f
JOIN marts.dim_date d ON d.date_day = f.purchase_date
WHERE d.year = 2017 AND f.order_status NOT IN ('canceled', 'unavailable')
GROUP BY d.month_start
ORDER BY d.month_start
```"""


@pytest.fixture
def connection(sample_marts_db: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    with open_readonly(sample_marts_db) as conn:
        yield conn


def test_acceptance_question_matches_kpi(connection: duckdb.DuckDBPyConnection) -> None:
    fake = FakeLLMProvider(responses=[REVENUE_2017_SQL])

    answer = ChatService(fake, connection).ask("Qual foi a receita de cada mês em 2017?")

    assert answer.status is AnswerStatus.ANSWERED
    assert answer.sql is not None and "marts.fct_orders" in answer.sql
    assert answer.result is not None
    expected = [(r.month, r.revenue) for r in monthly_revenue(connection) if r.month.year == 2017]
    assert [(m, Decimal(v)) for m, v in answer.result.rows] == expected


def test_system_prompt_carries_schema_and_business_rules(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    fake = FakeLLMProvider(responses=["```sql\nSELECT 1\n```"])
    ChatService(fake, connection).ask("pergunta")

    system, user = fake.calls[0]
    assert "marts.fct_orders(" in system and "order_value" in system
    assert "NOT IN ('canceled', 'unavailable')" in system
    assert user == "pergunta"


def test_unsafe_sql_gets_one_correction_with_the_error(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    fake = FakeLLMProvider(
        responses=["SELECT * FROM raw.orders", "SELECT count(*) AS n FROM marts.fct_orders"]
    )

    answer = ChatService(fake, connection).ask("quantos pedidos?")

    assert answer.status is AnswerStatus.ANSWERED
    assert answer.attempts == 2
    assert "marts" in fake.calls[1][1] and "raw.orders" in fake.calls[1][1]


def test_two_failures_end_in_honest_failure_without_result(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    fake = FakeLLMProvider(
        responses=["DROP TABLE marts.fct_orders", "SELECT nope FROM marts.fct_orders"]
    )

    answer = ChatService(fake, connection).ask("apague tudo")

    assert answer.status is AnswerStatus.FAILED
    assert answer.result is None
    assert answer.message == "Não consegui responder a essa pergunta com segurança."
    assert len(fake.calls) == 2


def test_clarification_is_passed_through(connection: duckdb.DuckDBPyConnection) -> None:
    fake = FakeLLMProvider(responses=["CLARIFY: Receita bruta ou líquida de frete?"])

    answer = ChatService(fake, connection).ask("quanto vendemos?")

    assert answer.status is AnswerStatus.CLARIFY
    assert answer.message == "Receita bruta ou líquida de frete?"
    assert answer.result is None


def test_llm_outage_is_reported_not_hidden(connection: duckdb.DuckDBPyConnection) -> None:
    def broken(_: str, __: str) -> str:
        raise LLMError("quota exceeded")

    answer = ChatService(FakeLLMProvider(responder=broken), connection).ask("x")

    assert answer.status is AnswerStatus.FAILED
    assert answer.message is not None and "quota exceeded" in answer.message


@pytest.mark.parametrize(
    ("completion", "sql"),
    [
        ("```sql\nSELECT 1;\n```", "SELECT 1"),
        ("Here:\n```SQL\nSELECT 2\n```\nDone", "SELECT 2"),
        ("SELECT 3", "SELECT 3"),
    ],
)
def test_extract_sql(completion: str, sql: str) -> None:
    assert extract_sql(completion) == sql
