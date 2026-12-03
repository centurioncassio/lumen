"""Tools the assistant may call (ADR-0014): validated KPIs first, guarded SQL as a fallback.

Every tool returns a JSON string. Errors are returned as {"erro": ...} so the model can
recover; they never raise into the conversation loop.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Final

import duckdb

from lumen.chat.executor import QueryTimeoutError, execute_bounded
from lumen.chat.guard import UnsafeSQLError, reject_order_fan_out, validate_select
from lumen.kpis.overview import GroupRevenue, revenue_by_state, summary, top_categories
from lumen.kpis.period import Period
from lumen.kpis.revenue import monthly_revenue
from lumen.llm.conversation import ToolCall, ToolSpec

SQL_TOOL: Final = "consultar_sql"
SQL_MAX_ROWS: Final = 200
SQL_ROWS_TO_MODEL: Final = 50
SQL_TIMEOUT_S: Final = 10.0

_PERIOD_PROPS: Final[dict[str, Any]] = {
    "inicio": {"type": "string", "description": "Data inicial inclusiva AAAA-MM-DD (opcional)"},
    "fim": {"type": "string", "description": "Data final inclusiva AAAA-MM-DD (opcional)"},
}


@dataclass(frozen=True)
class ToolRun:
    """One executed call: what was asked, the JSON result, and the SQL when there was one."""

    call: ToolCall
    result: str
    sql: str | None = None


def _money(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


_STATE_ORDER: Final = ("receita", "pedidos", "ticket_medio")


def _period(args: dict[str, Any]) -> Period:
    def parse(key: str) -> date | None:
        value = args.get(key)
        return date.fromisoformat(value) if value else None

    return Period(start=parse("inicio"), end=parse("fim"))


def _json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, default=str)


class ChatTools:
    def __init__(self, connection: duckdb.DuckDBPyConnection) -> None:
        self._connection = connection
        self._handlers: dict[str, Callable[[dict[str, Any]], tuple[Any, str | None]]] = {
            "resumo_do_negocio": self._summary,
            "receita_mensal": self._monthly,
            "top_categorias": self._categories,
            "receita_por_estado": self._states,
            SQL_TOOL: self._sql,
        }

    @property
    def specs(self) -> list[ToolSpec]:
        return [
            ToolSpec(
                "resumo_do_negocio",
                "Indicadores principais do período: receita, pedidos, ticket médio, pedidos "
                "entregues, pedidos atrasados, taxa de atraso (%) e nota média. Use para visão "
                "geral da empresa.",
                {"type": "object", "properties": _PERIOD_PROPS},
            ),
            ToolSpec(
                "receita_mensal",
                "Receita e pedidos por mês de compra.",
                {"type": "object", "properties": _PERIOD_PROPS},
            ),
            ToolSpec(
                "top_categorias",
                "Categorias de produto com maior receita (preço + frete dos itens).",
                {
                    "type": "object",
                    "properties": {
                        **_PERIOD_PROPS,
                        "limite": {"type": "integer", "description": "Quantas (padrão 5)"},
                    },
                },
            ),
            ToolSpec(
                "receita_por_estado",
                "Receita, pedidos e ticket médio por estado do cliente, do maior para o menor "
                "no critério de ordenar_por.",
                {
                    "type": "object",
                    "properties": {
                        **_PERIOD_PROPS,
                        "limite": {"type": "integer", "description": "Quantos (padrão 10)"},
                        "ordenar_por": {
                            "type": "string",
                            "enum": list(_STATE_ORDER),
                            "description": "Critério do ranking (padrão receita)",
                        },
                    },
                },
            ),
            ToolSpec(
                SQL_TOOL,
                "Último recurso, só se nenhuma outra ferramenta responder: executa UM SELECT "
                "de leitura nas tabelas marts.* (DuckDB). Nunca some valores de pedido depois "
                "de juntar com itens (duplica). Devolve colunas e até 50 linhas.",
                {
                    "type": "object",
                    "properties": {"sql": {"type": "string", "description": "Um único SELECT"}},
                    "required": ["sql"],
                },
            ),
        ]

    def run(self, call: ToolCall) -> ToolRun:
        handler = self._handlers.get(call.name)
        if handler is None:
            return ToolRun(call, _json({"erro": f"ferramenta desconhecida: {call.name}"}))
        try:
            payload, sql = handler(call.args)
        except (ValueError, TypeError, UnsafeSQLError, QueryTimeoutError, duckdb.Error) as error:
            return ToolRun(call, _json({"erro": str(error)}), call.args.get("sql"))
        return ToolRun(call, _json(payload), sql)

    def _summary(self, args: dict[str, Any]) -> tuple[Any, None]:
        s = summary(self._connection, _period(args))
        return {
            "receita": _money(s.revenue),
            "pedidos": s.orders,
            "ticket_medio": _money(s.average_ticket),
            "pedidos_entregues": s.delivered,
            "pedidos_atrasados": s.late,
            "taxa_atraso_pct": round(s.late_rate * 100, 2) if s.late_rate is not None else None,
            "avaliacoes": s.reviewed,
            "nota_media": round(s.average_review, 2) if s.average_review is not None else None,
        }, None

    def _monthly(self, args: dict[str, Any]) -> tuple[Any, None]:
        rows = monthly_revenue(self._connection, _period(args))
        return [
            {"mes": m.month.strftime("%Y-%m"), "receita": _money(m.revenue), "pedidos": m.orders}
            for m in rows
        ], None

    def _categories(self, args: dict[str, Any]) -> tuple[Any, None]:
        rows = top_categories(self._connection, _period(args), int(args.get("limite") or 5))
        return [
            {"categoria": g.name, "receita": _money(g.revenue), "pedidos": g.orders} for g in rows
        ], None

    def _states(self, args: dict[str, Any]) -> tuple[Any, None]:
        order = str(args.get("ordenar_por") or "receita")
        if order not in _STATE_ORDER:
            raise ValueError(f"ordenar_por must be one of {sorted(_STATE_ORDER)}, got {order!r}")
        groups = revenue_by_state(self._connection, _period(args))
        rank: dict[str, Callable[[GroupRevenue], float]] = {
            "receita": lambda g: float(g.revenue),
            "pedidos": lambda g: float(g.orders),
            "ticket_medio": lambda g: float(g.revenue) / g.orders if g.orders else -1.0,
        }
        rows = [
            {
                "estado": g.name,
                "receita": _money(g.revenue),
                "pedidos": g.orders,
                "ticket_medio": round(float(g.revenue) / g.orders, 2) if g.orders else None,
            }
            for g in sorted(groups, key=rank[order], reverse=True)
        ]
        return rows[: int(args.get("limite") or 10)], None

    def _sql(self, args: dict[str, Any]) -> tuple[Any, str]:
        sql = str(args.get("sql", "")).strip().rstrip(";")
        safe = validate_select(sql)
        reject_order_fan_out(safe)
        result = execute_bounded(
            self._connection,
            safe,
            max_rows=SQL_MAX_ROWS,
            timeout_s=SQL_TIMEOUT_S,
        )
        return {
            "colunas": result.columns,
            "linhas": [list(r) for r in result.rows[:SQL_ROWS_TO_MODEL]],
            "total_linhas": len(result.rows),
            "truncado": result.truncated or len(result.rows) > SQL_ROWS_TO_MODEL,
        }, sql
