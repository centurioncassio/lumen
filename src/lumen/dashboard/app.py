"""Lumen Streamlit app: KPI dashboard and SQL chat pages."""

from datetime import date
from html import escape
from pathlib import Path

import altair as alt
import duckdb
import streamlit as st

from lumen.analysis.delay_review import DelayReviewResult, analyze
from lumen.chat.service import AnswerStatus, ChatAnswer, ChatService
from lumen.dashboard.charts import (
    brl,
    decimal,
    integer,
    monthly_bars,
    monthly_line,
    percent,
    ranked_bars,
)
from lumen.dashboard.theme import DARK, LIGHT, Theme, page_css
from lumen.kpis.overview import Summary, revenue_by_state, summary, top_categories
from lumen.kpis.period import Period
from lumen.kpis.revenue import monthly_revenue
from lumen.llm.factory import ConfigurationError, build_provider
from lumen.quality.report import Status, build_report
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


RUN_RESULTS = Path("transform/target/run_results.json")
_QUALITY_LABEL = {Status.PASS: "OK", Status.WARN: "Atenção", Status.FAIL: "Falha"}

EXAMPLE_QUESTIONS = (
    "Qual foi a receita de cada mês em 2017?",
    "Quais as 5 categorias que mais faturaram?",
    "Qual estado tem o maior ticket médio?",
    "Quantos pedidos atrasaram em 2018?",
)


def _theme() -> Theme:
    return LIGHT if st.session_state.get("light_theme", False) else DARK


def _header(eyebrow: str, title: str, note: str = "") -> None:
    st.html(
        f'<div class="lm-header"><div><div class="lm-eyebrow">{escape(eyebrow)}</div>'
        f'<div class="lm-title">{escape(title)}</div></div>'
        f'<div class="lm-note">{escape(note)}</div></div>'
    )


def _kpi_cards(cards: list[tuple[str, str, str]]) -> None:
    """Render (label, value, hint) cards in one row."""
    body = "".join(
        f'<div class="lm-card lm-kpi"><div class="lm-kpi-label">{escape(label)}</div>'
        f'<div class="lm-kpi-value">{escape(value)}</div>'
        f'<div class="lm-kpi-hint">{escape(hint)}</div></div>'
        for label, value, hint in cards
    )
    st.html(f'<div class="lm-kpis" style="--cols:{len(cards)}">{body}</div>')


def _panel(key: str, title: str, subtitle: str, chart: alt.Chart | alt.LayerChart) -> None:
    with st.container(key=key):
        st.html(
            f'<div class="lm-chart-title">{escape(title)}</div>'
            f'<div class="lm-chart-sub">{escape(subtitle)}</div>'
        )
        st.altair_chart(chart, theme=None, height="stretch", width="stretch")


def dashboard_cards(kpis: Summary) -> list[tuple[str, str, str]]:
    return [
        ("Receita", brl(kpis.revenue), "itens + frete"),
        ("Pedidos", integer(kpis.orders), "sem cancelados"),
        (
            "Ticket médio",
            brl(kpis.average_ticket) if kpis.average_ticket is not None else "—",
            "receita ÷ pedidos",
        ),
        (
            "Entregas atrasadas",
            percent(kpis.late_rate) if kpis.late_rate is not None else "—",
            f"de {integer(kpis.delivered)} entregues",
        ),
        (
            "Nota média",
            decimal(kpis.average_review) if kpis.average_review is not None else "—",
            f"{integer(kpis.reviewed)} avaliações",
        ),
    ]


def dashboard_page() -> None:
    theme = _theme()
    connection = _connection()
    period = _period_filter(connection)
    kpis = summary(connection, period)

    _header(
        "Lumen · Vertex Store",
        "Visão geral de vendas",
        "Receita = itens + frete, exceto cancelados e indisponíveis (ADR-0010). "
        "Demais definições no ADR-0011.",
    )
    _kpi_cards(dashboard_cards(kpis))

    monthly = monthly_revenue(connection, period)
    months = [r.month for r in monthly]
    top, bottom = st.columns(2), st.columns(2)
    with top[0]:
        _panel(
            "panel-half-revenue",
            "Receita mensal",
            "R$, por mês da compra",
            monthly_bars(
                months,
                [float(r.revenue) for r in monthly],
                [brl(r.revenue) for r in monthly],
                theme,
            ),
        )
    with top[1]:
        _panel(
            "panel-half-orders",
            "Pedidos por mês",
            "pedidos que geram receita",
            monthly_line(months, [r.orders for r in monthly], theme),
        )
    categories = top_categories(connection, period)
    with bottom[0]:
        _panel(
            "panel-half-categories",
            "Top 10 categorias",
            "receita de itens + frete",
            ranked_bars(
                [c.name.replace("_", " ") for c in categories],
                [float(c.revenue) for c in categories],
                [brl(c.revenue) for c in categories],
                theme,
                horizontal=True,
            ),
        )
    states = revenue_by_state(connection, period)
    with bottom[1]:
        _panel(
            "panel-half-states",
            "Receita por estado",
            "estado do cliente",
            ranked_bars(
                [g.name for g in states],
                [float(g.revenue) for g in states],
                [brl(g.revenue) for g in states],
                theme,
                horizontal=False,
            ),
        )


def _delay_insights(result: DelayReviewResult) -> str:
    """Plain-language reading of the result, built only from computed numbers."""
    on_time, worst = result.bands[0], max(result.bands[1:], key=lambda b: b.low_score_share)
    c = result.comparison
    items = [
        f"<b>{percent(worst.low_score_share, 0)}</b> das notas são 1 ou 2 com "
        f"{escape(worst.label.lower())}, contra <b>{percent(on_time.low_score_share, 0)}</b> "
        "no prazo.",
        f"Atrasar custa <b>{decimal(c.difference)}</b> ponto de nota em média "
        f"(IC 95%: {decimal(c.ci_low)} a {decimal(c.ci_high)}).",
    ]
    return "".join(f'<div class="lm-insight">{item}</div>' for item in items)


def delay_review_page() -> None:
    theme = _theme()
    result = analyze(_connection())
    c = result.comparison

    _header(
        "Ciência de dados · ADR-0008",
        "Atraso na entrega vs. nota do cliente",
        "Associação, não causalidade: pedidos atrasados podem diferir em produto, "
        "região ou vendedor.",
    )
    _kpi_cards(
        [
            ("Nota no prazo", decimal(c.on_time_mean), "entregue até a data prometida"),
            ("Nota com atraso", decimal(c.late_mean), "entregue depois da data"),
            (
                "Diferença",
                decimal(c.difference),
                f"IC 95%: {decimal(c.ci_low)} a {decimal(c.ci_high)}",
            ),
            (
                "Base",
                integer(result.orders),
                f"pedidos; {integer(result.excluded_undelivered)} sem entrega fora",
            ),
        ]
    )

    left, right = st.columns([3, 2])
    with left:
        _panel(
            "panel-full-bands",
            "Nota média por faixa de atraso",
            "escala de 1 a 5; traço = IC 95%",
            ranked_bars(
                [b.label for b in result.bands],
                [b.mean_score for b in result.bands],
                [decimal(b.mean_score) for b in result.bands],
                theme,
                horizontal=False,
                value_title="Nota média",
                axis_expr="format(datum.value, '.0f')",
                domain=(0, 5),
                band_width=0.42,
                value_labels=True,
                intervals=[(b.ci_low, b.ci_high) for b in result.bands],
            ),
        )
    with right, st.container(key="panel-full-table"):
        rows = "".join(
            f"<tr><td>{escape(b.label.removesuffix(' de atraso'))}</td>"
            f"<td class='num'>{integer(b.orders)}</td>"
            f"<td class='num'>{decimal(b.mean_score)}</td>"
            f"<td class='num'>{percent(b.low_score_share)}</td></tr>"
            for b in result.bands
        )
        st.html(
            '<div class="lm-chart-title">Detalhe por faixa</div>'
            '<div class="lm-chart-sub">notas 1-2 = clientes insatisfeitos</div>'
            '<table class="lm-table"><thead><tr><th>Atraso</th><th class="num">Pedidos</th>'
            '<th class="num">Nota</th><th class="num">Notas 1-2</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>"
            f'<div class="lm-insights">{_delay_insights(result)}</div>'
        )


def quality_page() -> None:
    report = build_report(_connection(), RUN_RESULTS)
    _header(
        "Qualidade de dados · a cada execução",
        "Os dados são confiáveis?",
        "Falha = regra que precisa ser zero. Atenção = particularidade conhecida da fonte, "
        "mantida e documentada.",
    )
    dbt_hint = (
        f"dbt: {report.dbt.passed} testes OK, {report.dbt.failed} falhas"
        if report.dbt is not None
        else "resultado do dbt indisponível"
    )
    _kpi_cards(
        [
            ("Checks OK", str(report.count(Status.PASS)), f"de {len(report.results)} checks"),
            ("Atenção", str(report.count(Status.WARN)), "particularidades da fonte"),
            ("Falhas", str(report.count(Status.FAIL)), dbt_hint),
            (
                "Período",
                f"{report.first_purchase:%m/%Y} a {report.last_purchase:%m/%Y}",
                "datas de compra",
            ),
        ]
    )
    rows = "".join(
        f"<tr><td><span class='lm-pill lm-pill-{r.status.value}'>"
        f"{_QUALITY_LABEL[r.status]}</span></td>"
        f"<td>{escape(r.check.category)}</td><td>{escape(r.check.name)}</td>"
        f"<td class='num'>{integer(r.bad_rows)}</td><td class='num'>{integer(r.total)}</td>"
        f"<td class='num'>{percent(r.bad_rows / r.total, 2) if r.total else '—'}</td></tr>"
        for r in report.results
    )
    with st.container(key="panel-full-quality"):
        st.html(
            '<div class="lm-chart-title">Checks sobre os marts</div>'
            '<div class="lm-chart-sub">completude, unicidade, integridade e validade; '
            "mesmo relatório de <code>uv run python -m lumen.quality</code></div>"
            '<table class="lm-table lm-table-compact"><thead><tr><th>Status</th>'
            '<th>Categoria</th><th>Check</th><th class="num">Linhas afetadas</th>'
            '<th class="num">Verificadas</th><th class="num">%</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>"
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
    _header(
        "Chat · SQL visível",
        "Pergunte aos dados",
        "A SQL gerada fica sempre visível. Se eu não conseguir, digo que não consegui.",
    )
    try:
        service = ChatService(build_provider(), _connection())
    except ConfigurationError as error:
        st.error(f"Chat indisponível: {error}")
        chips = "".join(f'<span class="lm-chip">{escape(q)}</span>' for q in EXAMPLE_QUESTIONS)
        st.html(
            '<div class="lm-card lm-empty"><div class="lm-empty-title">'
            '<span class="lm-pulse"></span>Aguardando a chave da IA</div>'
            '<div class="lm-empty-text">Com a chave configurada no .env, o chat traduz a '
            "pergunta em SQL, executa só leitura nos marts e mostra a SQL junto da resposta. "
            "Exemplos do que você vai poder perguntar:</div>"
            f'<div class="lm-chips">{chips}</div></div>'
        )
        return

    question = st.chat_input("Ex.: Qual foi a receita de cada mês em 2017?")
    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"), st.spinner("Consultando..."):
            _show_answer(service.ask(question))


def render() -> None:
    st.set_page_config(page_title="Lumen — Vertex Store", layout="wide")
    st.sidebar.toggle("Tema claro", key="light_theme")
    st.html(page_css(_theme()))
    navigation = st.navigation(
        [
            st.Page(dashboard_page, title="Dashboard", url_path="dashboard", default=True),
            st.Page(delay_review_page, title="Atraso vs. nota", url_path="atraso-nota"),
            st.Page(quality_page, title="Qualidade", url_path="qualidade"),
            st.Page(chat_page, title="Chat", url_path="chat"),
        ]
    )
    navigation.run()
