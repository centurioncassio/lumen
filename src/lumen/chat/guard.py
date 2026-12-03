"""Static validation of LLM-generated SQL before it reaches the database (ADR-0007)."""

from typing import Final

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

ALLOWED_SCHEMA: Final = "marts"

_FORBIDDEN_NODES: Final = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Merge,
    exp.Drop,
    exp.Create,
    exp.Alter,
    exp.Command,
    exp.Copy,
    exp.Pragma,
    exp.Attach,
    exp.Detach,
    exp.Set,
    exp.Use,
)
_FORBIDDEN_FUNCTION_PREFIXES: Final = ("read_", "glob", "getenv")


class UnsafeSQLError(Exception):
    """The SQL is not a single read-only query over the allowed schema."""


def validate_select(sql: str) -> str:
    """Return the SQL unchanged if it is exactly one query reading only `marts.*` tables.

    Raises UnsafeSQLError with a reason the LLM can use to correct itself.
    """
    try:
        statements = [s for s in sqlglot.parse(sql, read="duckdb") if s is not None]
    except ParseError as error:
        raise UnsafeSQLError(f"SQL could not be parsed: {error}") from error
    if len(statements) != 1:
        raise UnsafeSQLError(f"Exactly one statement is allowed, got {len(statements)}.")

    root = statements[0]
    if not isinstance(root, exp.Query):
        raise UnsafeSQLError(f"Only SELECT queries are allowed, got {root.key.upper()}.")
    for node in root.walk():
        if isinstance(node, _FORBIDDEN_NODES):
            raise UnsafeSQLError(f"Forbidden operation: {node.key.upper()}.")
        if isinstance(node, exp.Func) and node.name.lower().startswith(
            _FORBIDDEN_FUNCTION_PREFIXES
        ):
            raise UnsafeSQLError(f"Forbidden function: {node.name}.")

    cte_names = {cte.alias_or_name.lower() for cte in root.find_all(exp.CTE)}
    for table in root.find_all(exp.Table):
        if not isinstance(table.this, exp.Identifier):
            raise UnsafeSQLError(f"Table functions are not allowed: {table.sql(dialect='duckdb')}.")
        if not table.db and not table.catalog and table.name.lower() in cte_names:
            continue
        if table.catalog or table.db.lower() != ALLOWED_SCHEMA:
            raise UnsafeSQLError(
                f"Only tables in the '{ALLOWED_SCHEMA}' schema are allowed "
                f"(use {ALLOWED_SCHEMA}.<table>), got {table.sql(dialect='duckdb')}."
            )
    return sql


# Order-level money columns: summing them after joining order items repeats each order.
_ORDER_TABLE = "fct_orders"
_ITEMS_TABLE = "fct_order_items"
_ORDER_MONEY_COLUMNS = frozenset({"order_value", "items_value", "freight_value", "payment_value"})


def reject_order_fan_out(sql: str) -> None:
    """Raise UnsafeSQLError when a SUM/AVG of an order-level value runs over a join with
    order items: the value is repeated once per item and the total is inflated (ADR-0014)."""
    root = sqlglot.parse_one(sql, read="duckdb")
    aliases: dict[str, str] = {}
    for table in root.find_all(exp.Table):
        aliases[table.alias_or_name.lower()] = table.name.lower()
    if {_ORDER_TABLE, _ITEMS_TABLE} - set(aliases.values()):
        return
    for aggregate in root.find_all(exp.Sum, exp.Avg):
        for column in aggregate.find_all(exp.Column):
            name = column.name.lower()
            owner = aliases.get(column.table.lower()) if column.table else None
            if name in _ORDER_MONEY_COLUMNS and (
                owner == _ORDER_TABLE or (owner is None and name != "freight_value")
            ):
                raise UnsafeSQLError(
                    f"{aggregate.sql(dialect='duckdb')} soma um valor do pedido depois de juntar "
                    "com os itens: cada pedido conta uma vez por item e o total fica inflado. "
                    "Use a ferramenta de indicadores ou some sem juntar com fct_order_items."
                )
