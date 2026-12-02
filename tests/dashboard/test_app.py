"""The dashboard renders without errors on the sample and shows the KPI totals."""

from decimal import Decimal
from pathlib import Path

import duckdb
import pytest
from streamlit.testing.v1 import AppTest

from lumen.kpis.revenue import monthly_revenue

ENTRY_POINT = Path(__file__).parents[2] / "streamlit_app.py"


def test_dashboard_renders_revenue_totals(
    sample_marts_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LUMEN_DUCKDB_PATH", str(sample_marts_db))
    with duckdb.connect(str(sample_marts_db), read_only=True) as connection:
        data = monthly_revenue(connection)
    total = sum((row.revenue for row in data), start=Decimal(0))

    app = AppTest.from_file(str(ENTRY_POINT)).run(timeout=30)

    assert not app.exception
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Receita total"] == f"R$ {total:,.2f}"
    assert metrics["Pedidos"] == f"{sum(row.orders for row in data):,}"
