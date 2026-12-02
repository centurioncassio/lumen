"""Idempotent load of the raw CSV files into the DuckDB `raw` schema."""

from pathlib import Path

import duckdb


def load_raw(
    connection: duckdb.DuckDBPyConnection, directory: Path, tables: dict[str, str]
) -> dict[str, int]:
    """(Re)create one `raw.<table>` per CSV, exactly as in the source. Returns row counts."""
    connection.execute("CREATE SCHEMA IF NOT EXISTS raw")
    counts: dict[str, int] = {}
    for file_name, table in sorted(tables.items(), key=lambda item: item[1]):
        connection.execute(
            f'CREATE OR REPLACE TABLE raw."{table}" AS SELECT * FROM read_csv(?, header = true)',
            [str(directory / file_name)],
        )
        row = connection.execute(f'SELECT count(*) FROM raw."{table}"').fetchone()
        assert row is not None
        counts[table] = int(row[0])
    return counts
