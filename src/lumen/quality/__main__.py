"""Print the data quality report as Markdown: `uv run python -m lumen.quality`.

Exits with status 1 when any ERROR check fails, so a pipeline can stop on it.
"""

import io
import sys
from pathlib import Path

from lumen.quality.report import Status, build_report, to_markdown
from lumen.settings import duckdb_path, open_readonly

RUN_RESULTS = Path("transform/target/run_results.json")


def main() -> int:
    with open_readonly(duckdb_path()) as connection:
        report = build_report(connection, RUN_RESULTS)
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    print(to_markdown(report))
    return 1 if report.count(Status.FAIL) else 0


if __name__ == "__main__":
    raise SystemExit(main())
