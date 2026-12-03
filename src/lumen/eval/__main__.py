"""On-demand eval run (free-tier limits): `uv run python -m lumen.eval`.

Uses the provider configured in `.env` with the response cache off, so every question
is a real call. Prints a README table row and saves the full report under evals/results/.
"""

import os
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from lumen.chat.service import ChatService
from lumen.eval.runner import MARKDOWN_HEADER, load_eval_set, markdown_row, run_eval, save_report
from lumen.llm.factory import build_provider
from lumen.settings import duckdb_path, open_readonly


def main() -> None:
    load_dotenv(Path(".env"))
    env = {**os.environ, "LUMEN_LLM_CACHE": "0"}
    provider = build_provider(env)
    connection = open_readonly(duckdb_path())
    report = run_eval(ChatService(provider, connection), connection, load_eval_set(), provider.name)
    today = date.today()
    out = Path("evals/results") / f"{today.isoformat()}-{provider.name.replace(':', '_')}.json"
    save_report(report, out)
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # TextIO on CPython
    print(MARKDOWN_HEADER)
    print(markdown_row(report, today))
    for o in report.outcomes:
        if not o.correct:
            print(f"- errou: {o.id} ({o.status})")
    print(f"Relatório: {out}")


if __name__ == "__main__":
    main()
