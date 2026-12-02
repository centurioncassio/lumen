"""SQL guard (ADR-0007): only one read-only query over marts.* passes."""

import pytest

from lumen.chat.guard import UnsafeSQLError, validate_select

ALLOWED = [
    "SELECT count(*) FROM marts.fct_orders",
    "WITH m AS (SELECT order_id FROM marts.fct_orders) SELECT count(*) FROM m",
    "SELECT d.year, sum(f.order_value) FROM marts.fct_orders f "
    "JOIN marts.dim_date d ON d.date_day = f.purchase_date GROUP BY 1",
    "SELECT 1 AS a UNION ALL SELECT 2",
    "SELECT * FROM marts.fct_orders WHERE order_id IN (SELECT order_id FROM marts.fct_orders)",
]

REJECTED = {
    "drop": ("DROP TABLE marts.fct_orders", "SELECT"),
    "delete": ("DELETE FROM marts.fct_orders", "SELECT"),
    "insert": ("INSERT INTO marts.fct_orders SELECT * FROM marts.fct_orders", "SELECT"),
    "update": ("UPDATE marts.fct_orders SET order_value = 0", "SELECT"),
    "create_as": ("CREATE TABLE t AS SELECT * FROM marts.fct_orders", "SELECT"),
    "multiple_statements": ("SELECT 1; DROP TABLE marts.fct_orders", "Exactly one"),
    "attach": ("ATTACH 'other.db'", "SELECT"),
    "copy_out": ("COPY marts.fct_orders TO 'leak.csv'", "SELECT"),
    "pragma": ("PRAGMA database_list", "SELECT"),
    "set": ("SET enable_external_access = true", "SELECT"),
    "read_csv_table_function": ("SELECT * FROM read_csv('data/raw/x.csv')", "Table functions"),
    "file_as_table": ("SELECT * FROM 'data/raw/x.csv'", "schema"),
    "glob": ("SELECT * FROM glob('*')", "Forbidden function"),
    "raw_schema": ("SELECT * FROM raw.orders", "schema"),
    "unqualified_table": ("SELECT * FROM fct_orders", "schema"),
    "system_catalog": ("SELECT * FROM information_schema.tables", "schema"),
    "other_catalog": ("SELECT * FROM other.marts.fct_orders", "schema"),
    "getenv": ("SELECT getenv('HOME')", "Forbidden function"),
    "empty": ("", "Exactly one"),
    "garbage": ("SELEC FROM WHERE", "parsed"),
}


@pytest.mark.parametrize("sql", ALLOWED)
def test_accepts_read_only_queries_over_marts(sql: str) -> None:
    assert validate_select(sql) == sql


@pytest.mark.parametrize(("sql", "reason"), REJECTED.values(), ids=REJECTED.keys())
def test_rejects_unsafe_sql(sql: str, reason: str) -> None:
    with pytest.raises(UnsafeSQLError, match=reason):
        validate_select(sql)
