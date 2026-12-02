"""Build a small, referentially consistent sample of the raw Olist data for tests and CI.

Run after `python -m lumen.ingestion`: `uv run python -m lumen.ingestion.sample`.
"""

from pathlib import Path

import duckdb

from lumen.ingestion.checksums import write_manifest
from lumen.ingestion.sources import RAW_TABLES

SAMPLE_ORDERS = 500
GEOLOCATION_ROWS_PER_ZIP_PREFIX = 5

# Deterministic selection: hashing the key gives a stable pseudo-random order.
_SAMPLE_QUERIES: dict[str, str] = {
    "orders": f"""
        SELECT * FROM raw.orders ORDER BY md5(order_id) LIMIT {SAMPLE_ORDERS}""",
    "order_items": """
        SELECT * FROM raw.order_items WHERE order_id IN (SELECT order_id FROM s_orders)""",
    "order_payments": """
        SELECT * FROM raw.order_payments WHERE order_id IN (SELECT order_id FROM s_orders)""",
    "order_reviews": """
        SELECT * FROM raw.order_reviews WHERE order_id IN (SELECT order_id FROM s_orders)""",
    "customers": """
        SELECT * FROM raw.customers WHERE customer_id IN (SELECT customer_id FROM s_orders)""",
    "products": """
        SELECT * FROM raw.products WHERE product_id IN (SELECT product_id FROM s_order_items)""",
    "sellers": """
        SELECT * FROM raw.sellers WHERE seller_id IN (SELECT seller_id FROM s_order_items)""",
    "product_category_name_translation": """
        SELECT * FROM raw.product_category_name_translation""",
    "geolocation": f"""
        SELECT * EXCLUDE (rn) FROM (
            SELECT *, row_number() OVER (
                PARTITION BY geolocation_zip_code_prefix
                ORDER BY geolocation_lat, geolocation_lng, geolocation_city, geolocation_state
            ) AS rn
            FROM raw.geolocation
            WHERE geolocation_zip_code_prefix IN (
                SELECT customer_zip_code_prefix FROM s_customers
                UNION SELECT seller_zip_code_prefix FROM s_sellers
            )
        ) WHERE rn <= {GEOLOCATION_ROWS_PER_ZIP_PREFIX}""",
}


def build_sample(database_path: Path, output_dir: Path) -> dict[str, int]:
    """Write one CSV per raw table (same file names as the source) plus a checksum manifest."""
    output_dir.mkdir(parents=True, exist_ok=True)
    file_by_table = {table: name for name, table in RAW_TABLES.items()}
    counts: dict[str, int] = {}
    with duckdb.connect(str(database_path), read_only=True) as connection:
        for table, query in _SAMPLE_QUERIES.items():
            connection.execute(f"CREATE TEMP TABLE s_{table} AS {query}")
            target = output_dir / file_by_table[table]
            connection.execute(
                f"COPY (SELECT * FROM s_{table} ORDER BY ALL) "
                f"TO '{target.as_posix()}' (HEADER, DELIMITER ',')"
            )
            row = connection.execute(f"SELECT count(*) FROM s_{table}").fetchone()
            assert row is not None
            counts[table] = int(row[0])
    write_manifest(output_dir / "olist.sha256", output_dir, list(RAW_TABLES))
    return counts


def main() -> None:
    counts = build_sample(Path("data/lumen.duckdb"), Path("tests/fixtures/olist_sample"))
    for table, count in counts.items():
        print(f"{table}: {count} rows")


if __name__ == "__main__":
    main()
