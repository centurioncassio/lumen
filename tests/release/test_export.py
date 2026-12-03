"""Marts export on the sample database: only marts, same rows, checksum pinned."""

from pathlib import Path

import duckdb

from lumen.ingestion.checksums import sha256_of
from lumen.release.export import describe_release, export_marts, read_pin, write_pin
from lumen.settings import open_readonly


def test_export_keeps_only_marts_with_same_rows(sample_marts_db: Path, tmp_path: Path) -> None:
    target = tmp_path / "out" / "lumen_marts.duckdb"

    counts = export_marts(sample_marts_db, target)

    with duckdb.connect(str(target), read_only=True) as out:
        schemas = {
            row[0]
            for row in out.execute(
                "SELECT DISTINCT table_schema FROM information_schema.tables"
            ).fetchall()
        }
        assert schemas == {"marts"}
    with open_readonly(sample_marts_db) as src:
        for table, count in counts.items():
            row = src.execute(f'SELECT count(*) FROM marts."{table}"').fetchone()
            assert row is not None and row[0] == count
    assert "fct_orders" in counts and len(counts) >= 6


def test_export_overwrites_previous_file(sample_marts_db: Path, tmp_path: Path) -> None:
    target = tmp_path / "lumen_marts.duckdb"
    target.write_bytes(b"stale")

    export_marts(sample_marts_db, target)

    with duckdb.connect(str(target), read_only=True) as out:
        assert out.execute("SELECT count(*) FROM marts.fct_orders").fetchone() is not None


def test_pin_round_trip(tmp_path: Path) -> None:
    asset = tmp_path / "lumen_marts.duckdb"
    asset.write_bytes(b"abc")
    release = describe_release("marts-x", asset)
    pin = tmp_path / "deploy" / "pin.json"

    write_pin(release, pin)

    assert read_pin(pin) == release
    assert release.sha256 == sha256_of(asset) and release.size_bytes == 3
