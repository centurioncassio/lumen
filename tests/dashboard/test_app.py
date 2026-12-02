"""The Streamlit pages render on the sample without errors."""

from decimal import Decimal
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from lumen.kpis.revenue import monthly_revenue
from lumen.settings import open_readonly

ENTRY_POINT = Path(__file__).parents[2] / "streamlit_app.py"


@pytest.fixture
def app_env(sample_marts_db: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("LUMEN_DUCKDB_PATH", str(sample_marts_db))
    return sample_marts_db


def test_dashboard_renders_revenue_totals(app_env: Path) -> None:
    with open_readonly(app_env) as connection:
        data = monthly_revenue(connection)
    total = sum((row.revenue for row in data), start=Decimal(0))

    app = AppTest.from_file(str(ENTRY_POINT)).run(timeout=30)

    assert not app.exception
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Receita total"] == f"R$ {total:,.2f}"
    assert metrics["Pedidos"] == f"{sum(row.orders for row in data):,}"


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
