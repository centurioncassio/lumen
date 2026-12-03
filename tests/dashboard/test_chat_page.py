"""Chat page with a fake assistant provider: conversation, no SQL by default, history."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def app_env(sample_marts_db: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("LUMEN_DUCKDB_PATH", str(sample_marts_db))
    return sample_marts_db


@pytest.mark.usefixtures("app_env")
def test_conversation_shows_text_hides_sql_and_keeps_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def chat_with_fake() -> None:
        import streamlit as st

        import lumen.llm.factory as factory
        from lumen.dashboard.app import chat_page
        from lumen.llm.conversation import AssistantTurn, ToolCall
        from lumen.llm.fake import FakeLLMProvider

        if "fake" not in st.session_state:
            sql = "SELECT count(*) AS vendedores FROM marts.dim_seller"
            st.session_state["fake"] = FakeLLMProvider(
                turns=[
                    AssistantTurn(tool_calls=(ToolCall("consultar_sql", {"sql": sql}),)),
                    AssistantTurn(text="Olá! A loja tem 3 vendedores na amostra."),
                    AssistantTurn(text="Claro, posso detalhar."),
                ]
            )
        factory.build_provider = lambda env=None: st.session_state["fake"]
        chat_page()

    app = AppTest.from_function(chat_with_fake).run(timeout=30)
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    app.chat_input[0].set_value("Quantos vendedores?").run(timeout=30)

    assert not app.exception
    texts = [m.value for m in app.markdown]
    assert any("vendedores na amostra" in t for t in texts)
    assert app.expander[0].label == "Ver como calculei"
    assert all(c.value in "SELECT count(*) AS vendedores FROM marts.dim_seller" for c in app.code)

    app.chat_input[0].set_value("e em detalhe?").run(timeout=30)

    fake = app.session_state["fake"]
    assert [m.text for m in fake.conversations[-1] if m.role == "user"] == [
        "Quantos vendedores?",
        "e em detalhe?",
    ]
    assert len([m for m in app.chat_message]) == 4


def test_result_chart_line_with_dates_serializes() -> None:
    """Regression: an untyped x shorthand made Altair infer types from dict data and fail."""
    from datetime import date

    from lumen.dashboard.charts import result_chart
    from lumen.dashboard.theme import DARK

    chart = result_chart(
        "line", "Mês", "Receita", [date(2018, 1, 1), date(2018, 2, 1)], [1.0, 2.0], DARK
    )

    assert chart.to_dict()["encoding"]["x"]["type"] == "temporal"
