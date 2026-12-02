"""Lumen dashboard (Streamlit)."""

from decimal import Decimal

import duckdb
import streamlit as st

from lumen.kpis.revenue import monthly_revenue
from lumen.settings import duckdb_path


@st.cache_resource
def _connection() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(duckdb_path()), read_only=True)


def render() -> None:
    st.set_page_config(page_title="Lumen — Vertex Store", layout="wide")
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
