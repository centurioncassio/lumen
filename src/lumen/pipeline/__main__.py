"""CLI: `uv run python -m lumen.pipeline`. Stops at the first failing step (exit code 1)."""

import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from lumen.ingestion.__main__ import main as ingest
from lumen.quality.__main__ import main as quality_report

DBT_DIR = Path("transform")


def dbt_build() -> int:
    command = [
        sys.executable,
        "-m",
        "dbt.cli.main",
        "build",
        "--project-dir",
        str(DBT_DIR),
        "--profiles-dir",
        str(DBT_DIR),
    ]
    return subprocess.run(command, check=False).returncode


def _ingest() -> int:
    ingest()
    return 0


STEPS: Sequence[tuple[str, Callable[[], int]]] = (
    ("ingestão", _ingest),
    ("dbt build", dbt_build),
    ("qualidade", quality_report),
)


def run(steps: Sequence[tuple[str, Callable[[], int]]] = STEPS) -> int:
    for name, step in steps:
        print(f"== {name}", flush=True)
        try:
            code = step()
        except Exception as error:  # any step failure must stop the run with a clear message
            print(f"== erro: {error!r}", flush=True)
            code = 1
        if code != 0:
            print(f"== falhou em: {name}", flush=True)
            return 1
    print("== pipeline ok", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
