"""Lumen Streamlit app: KPI dashboard and SQL chat pages."""

import json
from collections.abc import Sequence
from datetime import date
from html import escape
from pathlib import Path
from typing import TYPE_CHECKING

import altair as alt
import duckdb
import streamlit as st

from lumen.analysis.delay_review import DelayReviewResult, analyze
from lumen.dashboard.charts import (
    brl,
    brl_compact,
    decimal,
    integer,
    month_label,
    monthly_bars,
    monthly_line,
    percent,
    ranked_bars,
)
from lumen.dashboard.theme import DARK, LIGHT, Theme, page_css
from lumen.kpis.overview import GroupRevenue, Summary, revenue_by_state, summary, top_categories
from lumen.kpis.period import Period
from lumen.kpis.revenue import MonthlyRevenue, monthly_revenue
from lumen.quality.report import QualityReport, Status, build_report
from lumen.settings import duckdb_path, open_readonly

if TYPE_CHECKING:
    from lumen.chat.tools import ToolRun
    from lumen.llm.conversation import Message


def _db_key() -> str:
    return str(duckdb_path())


@st.cache_resource
def _connection(db_path: str) -> duckdb.DuckDBPyConnection:
    return open_readonly(Path(db_path))


@st.cache_data(show_spinner=False)
def _data_bounds(db_path: str) -> tuple[date, date]:
    row = (
        _connection(db_path)
        .execute("SELECT min(date_day), max(date_day) FROM marts.dim_date")
        .fetchone()
    )
    assert row is not None
    return row[0], row[1]


@st.cache_data(show_spinner=False)
def _dashboard_snapshot(
    db_path: str, start: date | None, end: date | None
) -> tuple[Summary, list[MonthlyRevenue], list[GroupRevenue], list[GroupRevenue]]:
    connection = _connection(db_path)
    period = Period(start, end)
    return (
        summary(connection, period),
        monthly_revenue(connection, period),
        top_categories(connection, period),
        revenue_by_state(connection, period),
    )


@st.cache_data(show_spinner=False)
def _delay_review_result(db_path: str) -> DelayReviewResult:
    return analyze(_connection(db_path))


@st.cache_data(show_spinner=False)
def _quality_report(db_path: str, run_results_path: str) -> QualityReport:
    return build_report(_connection(db_path), Path(run_results_path))


def _period_filter(db_path: str) -> Period:
    first, last = _data_bounds(db_path)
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


def _header(eyebrow: str, title: str, note: str = "", *, badge: str = "") -> None:
    badge_html = (
        f'<div class="lm-period-badge"><span class="lm-period-dot"></span>{escape(badge)}</div>'
        if badge
        else ""
    )
    note_html = f'<div class="lm-note">{escape(note)}</div>' if note else ""
    st.html(
        f'<div class="lm-header"><div><div class="lm-eyebrow">{escape(eyebrow)}</div>'
        f'<div class="lm-title">{escape(title)}</div></div>'
        f'<div class="lm-header-right">{badge_html}{note_html}</div></div>'
    )


def _kpi_cards(cards: list[tuple[str, str, str]], tones: Sequence[str] | None = None) -> None:
    """Render (label, value, hint) cards in one row with optional semantic accents."""
    card_tones = list(tones) if tones is not None else [""] * len(cards)
    body = "".join(
        f'<div class="lm-card lm-kpi{f" lm-kpi-{tone}" if tone else ""}">'
        f'<div class="lm-kpi-label">{escape(label)}</div>'
        f'<div class="lm-kpi-value">{escape(value)}</div>'
        f'<div class="lm-kpi-hint">{escape(hint)}</div></div>'
        for (label, value, hint), tone in zip(cards, card_tones, strict=True)
    )
    st.html(f'<div class="lm-kpis" style="--cols:{len(cards)}">{body}</div>')


def _panel(
    key: str,
    title: str,
    subtitle: str,
    chart: alt.Chart | alt.LayerChart,
    *,
    stat: str = "",
) -> None:
    stat_html = f'<div class="lm-chart-stat">{escape(stat)}</div>' if stat else ""
    with st.container(key=key):
        st.html(
            f'<div class="lm-panel-head"><div class="lm-chart-title">{escape(title)}</div>'
            f"{stat_html}</div>"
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


def _dashboard_tones(kpis: Summary) -> list[str]:
    late_tone = "warn" if (kpis.late_rate or 0.0) >= 0.05 else "good"
    review_tone = "good" if (kpis.average_review or 0.0) >= 4.0 else "warn"
    return ["", "secondary", "", late_tone, review_tone]


def _delay_band_colors(count: int, theme: Theme) -> list[str]:
    """Semantic progression from on-time (good) to severe delay (bad)."""
    palette = [theme.status_good, theme.accent, theme.status_warn, theme.status_bad]
    if count <= len(palette):
        return palette[:count]
    return [*palette[:-1], *[theme.status_bad] * (count - len(palette) + 1)]


def dashboard_page() -> None:
    theme = _theme()
    db_path = _db_key()
    period = _period_filter(db_path)
    kpis, monthly, categories, states = _dashboard_snapshot(db_path, period.start, period.end)

    period_badge = f"{period.start:%d/%m/%Y} a {period.end:%d/%m/%Y}"
    _header(
        "Lumen · Vertex Store",
        "Visão geral de vendas",
        "Receita = itens + frete, exceto cancelados e indisponíveis (ADR-0010). "
        "Demais definições no ADR-0011.",
        badge=period_badge,
    )
    _kpi_cards(dashboard_cards(kpis), tones=_dashboard_tones(kpis))

    months = [r.month for r in monthly]
    revenues = [float(r.revenue) for r in monthly]
    order_counts = [r.orders for r in monthly]

    rev_stat = ""
    if monthly:
        peak_rev = max(monthly, key=lambda r: r.revenue)
        rev_stat = f"Pico: {month_label(peak_rev.month)} ({brl_compact(peak_rev.revenue)})"

    ord_stat = ""
    if monthly:
        mean_orders = round(sum(order_counts) / len(order_counts))
        ord_stat = f"Média: {integer(mean_orders)}/mês"

    top, bottom = st.columns(2), st.columns(2)
    with top[0]:
        _panel(
            "panel-half-revenue",
            "Receita mensal",
            "R$ por mês da compra · linha tracejada = média mensal",
            monthly_bars(months, revenues, [brl(r.revenue) for r in monthly], theme),
            stat=rev_stat,
        )
    with top[1]:
        _panel(
            "panel-half-orders",
            "Pedidos por mês",
            "pedidos que geram receita · linha tracejada = média mensal",
            monthly_line(months, order_counts, theme),
            stat=ord_stat,
        )

    cat_stat = f"Líder: {categories[0].name.replace('_', ' ')}" if categories else ""
    with bottom[0]:
        _panel(
            "panel-half-categories",
            "Top 10 categorias",
            "receita de itens + frete · valores diretos nas barras",
            ranked_bars(
                [c.name.replace("_", " ") for c in categories],
                [float(c.revenue) for c in categories],
                [brl(c.revenue) for c in categories],
                theme,
                horizontal=True,
                value_labels=True,
                direct_labels=[brl_compact(c.revenue) for c in categories],
                highlight_first=True,
            ),
            stat=cat_stat,
        )

    state_stat = f"Líder: {states[0].name} ({brl_compact(states[0].revenue)})" if states else ""
    with bottom[1]:
        _panel(
            "panel-half-states",
            "Receita por estado",
            "estado do cliente · destaque no maior mercado",
            ranked_bars(
                [g.name for g in states],
                [float(g.revenue) for g in states],
                [brl(g.revenue) for g in states],
                theme,
                horizontal=False,
                highlight_first=True,
            ),
            stat=state_stat,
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
    result = _delay_review_result(_db_key())
    c = result.comparison
    band_colors = _delay_band_colors(len(result.bands), theme)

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
                f"pedidos; {integer(result.excluded_undelivered)} não entregues excluídos",
            ),
        ],
        tones=["good", "bad", "bad", "secondary"],
    )

    left, right = st.columns([5, 4])
    with left:
        _panel(
            "panel-chart-full-bands",
            "Nota média por faixa de atraso",
            "escala de 1 a 5 · traço vertical = IC 95% · linha tracejada = nota no prazo",
            ranked_bars(
                [b.label.removesuffix(" de atraso") for b in result.bands],
                [b.mean_score for b in result.bands],
                [decimal(b.mean_score) for b in result.bands],
                theme,
                horizontal=False,
                value_title="Nota média",
                axis_expr="format(datum.value, '.0f')",
                domain=(0, 5.2),
                band_width=0.44,
                value_labels=True,
                intervals=[(b.ci_low, b.ci_high) for b in result.bands],
                bar_colors=band_colors,
                reference_line=result.bands[0].mean_score if result.bands else None,
            ),
            stat=f"Queda: {decimal(c.difference)} pts",
        )
    with right, st.container(key="panel-full-table"):
        rows = "".join(
            f"<tr><td>{escape(b.label.removesuffix(' de atraso'))}</td>"
            f"<td class='num'>{integer(b.orders)}</td>"
            f"<td class='num'>{decimal(b.mean_score)}</td>"
            f"<td class='num'><span class='lm-share-cell'>"
            f"<span class='lm-share-track'><span class='lm-share-fill' "
            f"style='width:{min(b.low_score_share * 100, 100):.1f}%;background:{color}'></span>"
            f"</span>{percent(b.low_score_share)}</span></td></tr>"
            for b, color in zip(result.bands, band_colors, strict=True)
        )
        st.html(
            '<div class="lm-panel-head"><div class="lm-chart-title">Detalhe por faixa</div></div>'
            '<div class="lm-chart-sub">notas 1-2 = clientes insatisfeitos</div>'
            '<table class="lm-table"><thead><tr><th>Atraso</th><th class="num">Pedidos</th>'
            '<th class="num">Nota</th><th class="num">Notas 1-2</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>"
            f'<div class="lm-insights">{_delay_insights(result)}</div>'
        )


def quality_page() -> None:
    report = _quality_report(_db_key(), str(RUN_RESULTS))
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
    warns = report.count(Status.WARN)
    fails = report.count(Status.FAIL)
    _kpi_cards(
        [
            ("Checks OK", str(report.count(Status.PASS)), f"de {len(report.results)} checks"),
            ("Atenção", str(warns), "particularidades da fonte"),
            ("Falhas", str(fails), dbt_hint),
            (
                "Período",
                f"{report.first_purchase:%m/%Y} a {report.last_purchase:%m/%Y}",
                "datas de compra",
            ),
        ],
        tones=[
            "good",
            "warn" if warns > 0 else "good",
            "bad" if fails > 0 else "good",
            "secondary",
        ],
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
            '<div class="lm-panel-head">'
            '<div class="lm-chart-title">Checks sobre os marts</div>'
            f'<div class="lm-chart-stat">{len(report.results)} regras verificadas</div></div>'
            '<div class="lm-chart-sub">completude, unicidade, integridade e validade; '
            "mesmo relatório de <code>uv run python -m lumen.quality</code></div>"
            '<table class="lm-table lm-table-compact"><thead><tr><th>Status</th>'
            '<th>Categoria</th><th>Check</th><th class="num">Linhas afetadas</th>'
            '<th class="num">Verificadas</th><th class="num">%</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>"
        )


MAX_HISTORY_MESSAGES = 40
TOOL_LABELS = {
    "resumo_do_negocio": "Indicadores gerais",
    "receita_mensal": "Receita por mês",
    "top_categorias": "Categorias com maior receita",
    "receita_por_estado": "Receita por estado",
    "consultar_sql": "Consulta SQL (somente leitura)",
}


def _trim_history(history: list["Message"]) -> list["Message"]:
    """Keep the most recent messages, starting at a user turn so tool calls stay paired."""
    if len(history) <= MAX_HISTORY_MESSAGES:
        return history
    tail = history[-MAX_HISTORY_MESSAGES:]
    start = next((i for i, m in enumerate(tail) if m.role == "user"), len(tail))
    return tail[start:]


def _show_how_calculated(runs: list["ToolRun"]) -> None:
    if not runs:
        return
    with st.expander("Ver como calculei"):
        for run in runs:
            label = TOOL_LABELS.get(run.call.name, run.call.name)
            period = ", ".join(f"{k}: {v}" for k, v in run.call.args.items() if k != "sql")
            st.markdown(f"**{label}**" + (f" ({period})" if period else ""))
            if run.sql:
                st.code(run.sql, language="sql")


def _show_monthly_chart(runs: list["ToolRun"]) -> None:
    from lumen.dashboard.charts import result_chart

    monthly = [r for r in runs if r.call.name == "receita_mensal"]
    if not monthly:
        return
    result = json.loads(monthly[-1].result)
    rows = [r for r in result if r.get("receita") is not None] if isinstance(result, list) else []
    if len(rows) < 2:
        return
    months = [date.fromisoformat(f"{r['mes']}-01") for r in rows]
    chart = result_chart(
        "line", "Mês", "Receita (R$)", months, [r["receita"] for r in rows], _theme()
    )
    st.altair_chart(chart, theme=None, width="stretch")


def _show_reply(text: str, runs: list["ToolRun"]) -> None:
    st.markdown(text)
    _show_monthly_chart(runs)
    _show_how_calculated(runs)


def _wait_message(seconds: float) -> str:
    return (
        "A IA atingiu o limite de requisições por minuto do plano gratuito. "
        f"Aguardando {seconds:.0f} s para tentar de novo..."
    )


def chat_page() -> None:
    from lumen.chat.assistant import AssistantReply, ChatAssistant
    from lumen.chat.demo import HybridChat
    from lumen.llm.factory import ConfigurationError, build_hybrid, build_provider
    from lumen.llm.retry import notify_waits

    _header(
        "Chat · Assistente de dados",
        "Converse com os dados",
        "Pergunte do seu jeito. Os números vêm dos indicadores validados, e o cálculo fica "
        'em "Ver como calculei".',
    )
    try:
        hybrid = build_hybrid()
        connection = _connection(_db_key())
        if hybrid is None:
            assistant = ChatAssistant(build_provider(), connection)

            def respond(history: list["Message"], question: str) -> "AssistantReply":
                return assistant.respond(history, question)
        else:
            demo = HybridChat(
                connection, hybrid.offline, hybrid.real, hybrid.free_questions, EXAMPLE_QUESTIONS
            )

            def respond(history: list["Message"], question: str) -> "AssistantReply":
                used: int = st.session_state.setdefault("chat_free_used", 0)
                result = demo.respond(history, question, used)
                st.session_state["chat_free_used"] = used + int(result.used_free_question)
                return result.reply
    except ConfigurationError as error:
        st.error(f"Chat indisponível: {error}")
        chips = "".join(f'<span class="lm-chip">{escape(q)}</span>' for q in EXAMPLE_QUESTIONS)
        st.html(
            '<div class="lm-card lm-empty"><div class="lm-empty-title">'
            '<span class="lm-pulse"></span>Aguardando a chave da IA</div>'
            '<div class="lm-empty-text">Com a chave configurada no .env, você conversa com '
            "os dados em português e recebe respostas simples, com números dos indicadores "
            "validados. Exemplos do que você vai poder perguntar:</div>"
            f'<div class="lm-chips">{chips}</div></div>'
        )
        return

    log: list[tuple[str, str, list[ToolRun]]] = st.session_state.setdefault("chat_log", [])
    history: list[Message] = st.session_state.setdefault("chat_history", [])
    if log and st.button("Nova conversa"):
        st.session_state["chat_log"] = []
        st.session_state["chat_history"] = []
        st.rerun()
    if not log:
        st.caption("Sugestões: " + " · ".join(EXAMPLE_QUESTIONS))
    for role, text, runs in log:
        with st.chat_message(role):
            if role == "assistant":
                _show_reply(text, runs)
            else:
                st.markdown(text)

    question = st.chat_input("Pergunte qualquer coisa sobre os dados da Vertex Store")
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"), st.spinner("Analisando os dados..."):
            waiting = st.empty()

            def show_wait(seconds: float) -> None:
                waiting.info(_wait_message(seconds))

            try:
                with notify_waits(show_wait):
                    reply = respond(history, question)
            finally:
                waiting.empty()
            _show_reply(reply.text, reply.runs)
        log += [("user", question, []), ("assistant", reply.text, reply.runs)]
        st.session_state["chat_history"] = _trim_history(reply.history)


def render() -> None:
    st.set_page_config(page_title="Lumen — Vertex Store", layout="wide")
    st.sidebar.html(
        '<div class="lm-brand">'
        '<div class="lm-brand-name"><span class="lm-brand-dot"></span>LUMEN</div>'
        '<div class="lm-brand-sub">Vertex Store · Inteligência</div>'
        "</div>"
    )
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
