"""Lumen Streamlit app: KPI dashboard and SQL chat pages."""

from datetime import date

import duckdb
import streamlit as st

from lumen.analysis.delay_review import analyze
from lumen.chat.service import AnswerStatus, ChatAnswer, ChatService
from lumen.kpis.overview import revenue_by_state, summary, top_categories
from lumen.kpis.period import Period
from lumen.kpis.revenue import monthly_revenue
from lumen.llm.factory import ConfigurationError, build_provider
from lumen.settings import duckdb_path, open_readonly


@st.cache_resource
def _connection() -> duckdb.DuckDBPyConnection:
    return open_readonly(duckdb_path())


def _data_bounds(connection: duckdb.DuckDBPyConnection) -> tuple[date, date]:
    row = connection.execute("SELECT min(date_day), max(date_day) FROM marts.dim_date").fetchone()
    assert row is not None
    return row[0], row[1]


def _period_filter(connection: duckdb.DuckDBPyConnection) -> Period:
    first, last = _data_bounds(connection)
    chosen = st.sidebar.date_input(
        "Período (data da compra)", value=(first, last), min_value=first, max_value=last
    )
    if isinstance(chosen, tuple) and len(chosen) == 2:
        return Period(chosen[0], chosen[1])
    return Period(first, last)


def _brl(value: object) -> str:
    return f"R$ {value:,.2f}"


def dashboard_page() -> None:
    st.title("Lumen · Vertex Store")
    st.caption(
        "Receita = itens + frete, exceto pedidos cancelados ou indisponíveis (ADR-0010). "
        "Demais definições no ADR-0011."
    )
    connection = _connection()
    period = _period_filter(connection)
    kpis = summary(connection, period)

    columns = st.columns(5)
    columns[0].metric("Receita total", _brl(kpis.revenue))
    columns[1].metric("Pedidos", f"{kpis.orders:,}")
    columns[2].metric(
        "Ticket médio", _brl(kpis.average_ticket) if kpis.average_ticket is not None else "—"
    )
    columns[3].metric(
        "Entregas atrasadas", f"{kpis.late_rate:.1%}" if kpis.late_rate is not None else "—"
    )
    columns[4].metric(
        "Nota média", f"{kpis.average_review:.2f}" if kpis.average_review is not None else "—"
    )

    monthly = monthly_revenue(connection, period)
    st.subheader("Receita e pedidos por mês")
    st.bar_chart(
        {"Mês": [r.month for r in monthly], "Receita (R$)": [float(r.revenue) for r in monthly]},
        x="Mês",
        y="Receita (R$)",
    )
    st.line_chart(
        {"Mês": [r.month for r in monthly], "Pedidos": [r.orders for r in monthly]},
        x="Mês",
        y="Pedidos",
    )

    left, right = st.columns(2)
    categories = top_categories(connection, period)
    left.subheader("Top 10 categorias por receita")
    left.bar_chart(
        {
            "Categoria": [c.name for c in categories],
            "Receita (R$)": [float(c.revenue) for c in categories],
        },
        x="Categoria",
        y="Receita (R$)",
        horizontal=True,
    )
    states = revenue_by_state(connection, period)
    right.subheader("Receita por estado")
    right.bar_chart(
        {"Estado": [g.name for g in states], "Receita (R$)": [float(g.revenue) for g in states]},
        x="Estado",
        y="Receita (R$)",
    )


def delay_review_page() -> None:
    st.title("Atraso na entrega vs. nota do cliente")
    st.caption(
        "Pedidos entregues e avaliados, todo o período. Associação, não causalidade: "
        "pedidos atrasados podem diferir em produto, região ou vendedor (ADR-0008)."
    )
    result = analyze(_connection())
    c = result.comparison

    columns = st.columns(3)
    columns[0].metric("Nota média no prazo", f"{c.on_time_mean:.2f}")
    columns[1].metric("Nota média com atraso", f"{c.late_mean:.2f}")
    columns[2].metric(
        "Diferença (IC 95%)", f"{c.difference:.2f}", help=f"{c.ci_low:.2f} a {c.ci_high:.2f}"
    )

    st.subheader("Nota média por faixa de atraso")
    st.bar_chart(
        {
            "Faixa": [b.label for b in result.bands],
            "Nota média": [b.mean_score for b in result.bands],
        },
        x="Faixa",
        y="Nota média",
    )
    st.dataframe(
        [
            {
                "Faixa": b.label,
                "Pedidos": b.orders,
                "Nota média": round(b.mean_score, 2),
                "IC 95%": f"{b.ci_low:.2f} a {b.ci_high:.2f}",
                "Notas 1-2": f"{b.low_score_share:.1%}",
            }
            for b in result.bands
        ],
        hide_index=True,
    )
    st.caption(
        f"Base: {result.orders:,} pedidos. {result.excluded_undelivered:,} avaliados sem "
        "entrega ficaram de fora. Detalhes em docs/analysis/atraso-vs-nota.md."
    )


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
            st.Page(delay_review_page, title="Atraso vs. nota", url_path="atraso-nota"),
            st.Page(chat_page, title="Chat", url_path="chat"),
        ]
    )
    navigation.run()
