"""Lumen Streamlit app: KPI dashboard and SQL chat pages."""

from decimal import Decimal

import duckdb
import streamlit as st

from lumen.chat.service import AnswerStatus, ChatAnswer, ChatService
from lumen.kpis.revenue import monthly_revenue
from lumen.llm.factory import ConfigurationError, build_provider
from lumen.settings import duckdb_path, open_readonly


@st.cache_resource
def _connection() -> duckdb.DuckDBPyConnection:
    return open_readonly(duckdb_path())


def dashboard_page() -> None:
    st.title("Lumen · Vertex Store")
    st.caption("Receita = itens + frete, exceto pedidos cancelados ou indisponíveis (ADR-0010).")

    data = monthly_revenue(_connection())
    chart_data = {
        "Mês": [row.month for row in data],
        "Receita (R$)": [float(row.revenue) for row in data],
        "Pedidos": [row.orders for row in data],
    }

    total = sum((row.revenue for row in data), start=Decimal(0))
    left, right = st.columns(2)
    left.metric("Receita total", f"R$ {total:,.2f}")
    right.metric("Pedidos", f"{sum(row.orders for row in data):,}")

    st.subheader("Receita mensal")
    st.bar_chart(chart_data, x="Mês", y="Receita (R$)")


def _show_answer(answer: ChatAnswer) -> None:
    if answer.status is AnswerStatus.CLARIFY:
        st.info(f"Preciso de um esclarecimento: {answer.message}")
        return
    if answer.status is AnswerStatus.FAILED:
        st.warning(answer.message or "Não consegui responder.")
        if answer.sql:
            with st.expander("Última SQL tentada (não executada com sucesso)"):
                st.code(answer.sql, language="sql")
        return
    assert answer.sql is not None and answer.result is not None
    st.code(answer.sql, language="sql")
    rows = [dict(zip(answer.result.columns, row, strict=True)) for row in answer.result.rows]
    st.dataframe(rows, hide_index=True)
    if answer.result.truncated:
        st.caption(f"Resultado limitado às primeiras {len(answer.result.rows)} linhas.")


def chat_page() -> None:
    st.title("Pergunte aos dados")
    st.caption("A SQL gerada fica sempre visível. Se eu não conseguir, digo que não consegui.")
    try:
        service = ChatService(build_provider(), _connection())
    except ConfigurationError as error:
        st.error(f"Chat indisponível: {error}")
        return

    question = st.chat_input("Ex.: Qual foi a receita de cada mês em 2017?")
    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"), st.spinner("Consultando..."):
            _show_answer(service.ask(question))


def render() -> None:
    st.set_page_config(page_title="Lumen — Vertex Store", layout="wide")
    navigation = st.navigation(
        [
            st.Page(dashboard_page, title="Dashboard", url_path="dashboard", default=True),
            st.Page(chat_page, title="Chat", url_path="chat"),
        ]
    )
    navigation.run()
