"""The Streamlit pages render on the sample without errors."""

from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from lumen.kpis.overview import summary
from lumen.kpis.period import Period
from lumen.settings import open_readonly

ENTRY_POINT = Path(__file__).parents[2] / "streamlit_app.py"


@pytest.fixture
def app_env(sample_marts_db: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("LUMEN_DUCKDB_PATH", str(sample_marts_db))
    return sample_marts_db


def test_dashboard_renders_kpis(app_env: Path) -> None:
    with open_readonly(app_env) as connection:
        kpis = summary(connection)
    assert kpis.average_ticket is not None and kpis.late_rate is not None
    assert kpis.average_review is not None

    app = AppTest.from_file(str(ENTRY_POINT)).run(timeout=30)

    assert not app.exception
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics == {
        "Receita total": f"R$ {kpis.revenue:,.2f}",
        "Pedidos": f"{kpis.orders:,}",
        "Ticket médio": f"R$ {kpis.average_ticket:,.2f}",
        "Entregas atrasadas": f"{kpis.late_rate:.1%}",
        "Nota média": f"{kpis.average_review:.2f}",
    }


def test_period_filter_narrows_the_kpis(app_env: Path) -> None:
    with open_readonly(app_env) as connection:
        kpis_2017 = summary(connection, Period(date(2017, 1, 1), date(2017, 12, 31)))

    app = AppTest.from_file(str(ENTRY_POINT)).run(timeout=30)
    app.sidebar.date_input[0].set_value((date(2017, 1, 1), date(2017, 12, 31))).run(timeout=30)

    assert not app.exception
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Receita total"] == f"R$ {kpis_2017.revenue:,.2f}"
    assert metrics["Pedidos"] == f"{kpis_2017.orders:,}"


@pytest.mark.usefixtures("app_env")
def test_delay_review_page_shows_comparison() -> None:
    def page_only() -> None:
        from lumen.dashboard.app import delay_review_page

        delay_review_page()

    app = AppTest.from_function(page_only).run(timeout=30)

    assert not app.exception
    assert [m.label for m in app.metric] == [
        "Nota média no prazo",
        "Nota média com atraso",
        "Diferença (IC 95%)",
    ]


@pytest.mark.usefixtures("app_env")
def test_chat_page_without_llm_config_shows_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    def chat_only() -> None:
        from lumen.dashboard.app import chat_page

        chat_page()

    app = AppTest.from_function(chat_only).run(timeout=30)

    assert not app.exception
    assert any("GEMINI_API_KEY" in error.value for error in app.error)
