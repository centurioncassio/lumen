"""CLI: `uv run python -m lumen.release <tag> [--publish]`.

Builds dist/lumen_marts.duckdb from the local database and pins its checksum in
deploy/marts_release.json. With --publish, creates the GitHub Release with `gh`.
"""

import argparse
import subprocess
from pathlib import Path

from lumen.release.export import ASSET_NAME, describe_release, export_marts, write_pin
from lumen.settings import duckdb_path

ATTRIBUTION = "Dados: Olist Brazilian E-Commerce Public Dataset (Kaggle), CC BY-NC-SA 4.0."


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m lumen.release")
    parser.add_argument("tag", help="release tag, e.g. marts-2026-12-03")
    parser.add_argument("--publish", action="store_true", help="create the GitHub Release")
    args = parser.parse_args()

    asset = Path("dist") / ASSET_NAME
    counts = export_marts(duckdb_path(), asset)
    for table, count in counts.items():
        print(f"marts.{table}: {count} rows")
    release = describe_release(args.tag, asset)
    write_pin(release)
    print(f"{release.asset}: {release.size_bytes} bytes, sha256 {release.sha256}")
    if args.publish:
        subprocess.run(
            [
                "gh",
                "release",
                "create",
                args.tag,
                str(asset),
                "--title",
                f"Marts {args.tag}",
                "--notes",
                f"Banco DuckDB só com os marts (ADR-0009). sha256: {release.sha256}. {ATTRIBUTION}",
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
