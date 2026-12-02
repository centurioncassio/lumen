"""Versioned prompt rendering. The schema is introspected so the prompt never drifts from marts."""

from importlib import resources
from typing import Final

import duckdb

from lumen.chat.guard import ALLOWED_SCHEMA

PROMPT_VERSION: Final = "sql_generation_v1"


def describe_schema(connection: duckdb.DuckDBPyConnection) -> str:
    rows = connection.execute(
        """
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = ?
        ORDER BY table_name, ordinal_position
        """,
        [ALLOWED_SCHEMA],
    ).fetchall()
    tables: dict[str, list[str]] = {}
    for table, column, data_type in rows:
        tables.setdefault(table, []).append(f"{column} {data_type}")
    return "\n".join(
        f"- {ALLOWED_SCHEMA}.{table}({', '.join(columns)})" for table, columns in tables.items()
    )


def render_system_prompt(connection: duckdb.DuckDBPyConnection) -> str:
    bounds = connection.execute(
        f"SELECT min(date_day), max(date_day) FROM {ALLOWED_SCHEMA}.dim_date"
    ).fetchone()
    assert bounds is not None
    template = (resources.files("lumen.chat") / "prompts" / f"{PROMPT_VERSION}.md").read_text(
        encoding="utf-8"
    )
    return template.format(
        schema=describe_schema(connection), first_day=bounds[0], last_day=bounds[1]
    )
