"""Plain-Portuguese explanation of a chat result (ADR-0007: the model never sees the database).

The model receives only the question, the SQL and a bounded summary of the result. An
explanation quoting a number absent from that material is discarded, never shown.
"""

import re
from decimal import Decimal, InvalidOperation
from importlib import resources
from typing import Final

from lumen.chat.executor import QueryResult
from lumen.llm.provider import LLMError, LLMProvider

PROMPT_VERSION: Final = "explanation_v1"
SUMMARY_ROWS: Final = 20

# A number as written in pt-BR (1.234,56) or plain (1234.56 / 1234); thousand groups optional.
_NUMBER = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?")


def summarize_result(result: QueryResult) -> str:
    lines = [
        f"Colunas: {', '.join(result.columns)}",
        f"Linhas: {len(result.rows)}{' (truncado)' if result.truncated else ''}",
    ]
    lines += [" | ".join(str(value) for value in row) for row in result.rows[:SUMMARY_ROWS]]
    if len(result.rows) > SUMMARY_ROWS:
        lines.append(f"... (+{len(result.rows) - SUMMARY_ROWS} linhas não mostradas)")
    return "\n".join(lines)


def _parse(token: str) -> tuple[Decimal, int] | None:
    """Value and decimal places of a number token, reading `.`/`,` the pt-BR way."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", token):
        token = token.replace(".", "")
    token = token.replace(",", ".")
    try:
        value = Decimal(token)
    except InvalidOperation:
        return None
    exponent = value.as_tuple().exponent
    places = -exponent if isinstance(exponent, int) and exponent < 0 else 0
    return value, places


def _source_numbers(*texts: str) -> list[Decimal]:
    found: list[Decimal] = []
    for text in texts:
        for token in re.findall(r"-?\d+(?:\.\d+)?", text):
            found.append(Decimal(token))
    return found


def cites_only_known_numbers(explanation: str, question: str, sql: str, summary: str) -> bool:
    """True when every number in the explanation equals (at its shown precision) a number
    present in the question, the SQL or the result summary."""
    known = _source_numbers(question, sql, summary)
    for token in _NUMBER.findall(explanation):
        parsed = _parse(token)
        if parsed is None:
            return False
        value, places = parsed
        quantum = Decimal(1).scaleb(-places)
        if not any(abs(k).quantize(quantum) == value for k in known):
            return False
    return True


def explain_result(
    provider: LLMProvider, question: str, sql: str, result: QueryResult
) -> str | None:
    """Explanation in Portuguese, or None when the model fails or cites an unknown number."""
    summary = summarize_result(result)
    system = (resources.files("lumen.chat") / "prompts" / f"{PROMPT_VERSION}.md").read_text(
        encoding="utf-8"
    )
    user = f"Pergunta: {question}\n\nSQL:\n{sql}\n\nResultado:\n{summary}"
    try:
        explanation = provider.complete(system, user).strip()
    except LLMError:
        return None
    if not explanation or not cites_only_known_numbers(explanation, question, sql, summary):
        return None
    return explanation
