"""Explanation with a fake LLM: only numbers present in question/SQL/result survive."""

from datetime import date
from decimal import Decimal

import pytest

from lumen.chat.executor import QueryResult
from lumen.chat.explain import cites_only_known_numbers, explain_result, summarize_result
from lumen.llm.fake import FakeLLMProvider
from lumen.llm.provider import LLMError

QUESTION = "Qual foi a receita de cada mês em 2017?"
SQL = "SELECT d.month, sum(f.order_value) AS receita FROM marts.fct_orders f GROUP BY 1"
RESULT = QueryResult(
    columns=["month", "receita"],
    rows=[(1, Decimal("136943.46")), (11, Decimal("1172191.68")), (12, Decimal("861526.77"))],
    truncated=False,
)


def test_explanation_with_result_numbers_is_kept() -> None:
    text = "Em 2017 o pico foi no mês 11, com R$ 1.172.191,68; janeiro teve 136943.46."
    fake = FakeLLMProvider(responses=[text])

    assert explain_result(fake, QUESTION, SQL, RESULT) == text


@pytest.mark.parametrize(
    "text",
    [
        "A receita cresceu 755% no ano.",  # computed percentage
        "O total do ano foi R$ 2.170.661,91.",  # computed sum
        "Novembro faturou cerca de 1,2 milhão.",  # rounded
        "Dezembro teve R$ 861.526,78.",  # off by one cent
        "A receita cresceu 12% no ano.",  # percentage equal to a month number
        "Novembro rendeu 11 vezes mais.",  # ratio equal to a month number
        "Novembro somou 1172192.",  # known value rounded to an integer
        "Janeiro teve saldo de -136943,46.",  # sign flipped
    ],
)
def test_explanation_citing_absent_number_is_discarded(text: str) -> None:
    fake = FakeLLMProvider(responses=[text])

    assert explain_result(fake, QUESTION, SQL, RESULT) is None


def test_model_receives_only_question_sql_and_summary() -> None:
    fake = FakeLLMProvider(responses=["ok"])

    explain_result(fake, QUESTION, SQL, RESULT)

    _, user = fake.calls[0]
    assert user == f"Pergunta: {QUESTION}\n\nSQL:\n{SQL}\n\nResultado:\n{summarize_result(RESULT)}"


def test_summary_is_bounded() -> None:
    big = QueryResult(columns=["n"], rows=[(i,) for i in range(100)], truncated=True)

    summary = summarize_result(big)

    assert "Linhas: 100 (truncado)" in summary
    assert "+80 linhas não mostradas" in summary
    assert "\n99" not in summary


def test_llm_failure_means_no_explanation() -> None:
    fake = FakeLLMProvider(responder=lambda s, u: (_ for _ in ()).throw(LLMError("down")))

    assert explain_result(fake, QUESTION, SQL, RESULT) is None


def test_dates_and_years_from_sources_are_known() -> None:
    summary = summarize_result(
        QueryResult(columns=["mes", "n"], rows=[(date(2018, 3, 1), 42)], truncated=False)
    )

    assert cites_only_known_numbers("Em março de 2018 foram 42.", "", "", summary)
