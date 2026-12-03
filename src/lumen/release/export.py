"""Export only the `marts` schema to a fresh DuckDB file, and pin its checksum in git."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Final

import duckdb

from lumen.chat.guard import ALLOWED_SCHEMA
from lumen.ingestion.checksums import sha256_of

ASSET_NAME: Final = "lumen_marts.duckdb"
PIN_PATH: Final = Path("deploy/marts_release.json")


@dataclass(frozen=True)
class MartsRelease:
    tag: str
    asset: str
    sha256: str
    size_bytes: int


def export_marts(source: Path, target: Path) -> dict[str, int]:
    """Copy every table of `marts` from `source` into a new `target`; returns row counts.

    Nothing from the raw or staging schemas reaches the target.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    counts: dict[str, int] = {}
    with duckdb.connect(str(target)) as conn:
        db_row = conn.execute("SELECT current_database()").fetchone()
        if db_row is None:
            raise RuntimeError("could not read the target database name")
        dst = f'"{db_row[0]}".{ALLOWED_SCHEMA}'  # qualified: the file name may equal the schema
        conn.execute("ATTACH ? AS src (READ_ONLY)", [str(source)])
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_catalog = 'src' AND table_schema = ? ORDER BY table_name",
                [ALLOWED_SCHEMA],
            ).fetchall()
        ]
        conn.execute(f"CREATE SCHEMA {dst}")
        for table in tables:
            conn.execute(
                f'CREATE TABLE {dst}."{table}" AS SELECT * FROM src.{ALLOWED_SCHEMA}."{table}"'
            )
            row = conn.execute(f'SELECT count(*) FROM {dst}."{table}"').fetchone()
            if row is None:
                raise RuntimeError(f"could not count rows of marts.{table}")
            counts[table] = int(row[0])
        conn.execute("DETACH src")
    return counts


def describe_release(tag: str, asset_path: Path) -> MartsRelease:
    return MartsRelease(
        tag=tag,
        asset=asset_path.name,
        sha256=sha256_of(asset_path),
        size_bytes=asset_path.stat().st_size,
    )


def write_pin(release: MartsRelease, path: Path = PIN_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(release), indent=2) + "\n", encoding="utf-8", newline="\n")


def read_pin(path: Path = PIN_PATH) -> MartsRelease:
    return MartsRelease(**json.loads(path.read_text(encoding="utf-8")))
