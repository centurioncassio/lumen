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

# A number as written in pt-BR (1.234,56) or plain (1234.56 / 1234), with its sign and an
# optional suffix that marks a derived quantity (percentage, ratio).
_NUMBER = re.compile(
    r"(?<![\w.,])(-?)(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)"
    r"(\s*(?:%|por\s*cento|vezes|x\b))?",
    re.IGNORECASE,
)
# Source numbers: a leading minus counts only when it is not a separator (as in 2017-01-01).
_SOURCE_NUMBER = re.compile(r"(?<![\w.-])-?\d+(?:\.\d+)?|\d+(?:\.\d+)?")


def summarize_result(result: QueryResult) -> str:
    lines = [
        f"Colunas: {', '.join(result.columns)}",
        f"Linhas: {len(result.rows)}{' (truncado)' if result.truncated else ''}",
    ]
    lines += [" | ".join(str(value) for value in row) for row in result.rows[:SUMMARY_ROWS]]
    if len(result.rows) > SUMMARY_ROWS:
        lines.append(f"... (+{len(result.rows) - SUMMARY_ROWS} linhas não mostradas)")
    return "\n".join(lines)


def _parse(sign: str, token: str) -> Decimal | None:
    """Value of a number token, reading `.`/`,` the pt-BR way."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", token):
        token = token.replace(".", "")
    try:
        return Decimal(sign + token.replace(",", "."))
    except InvalidOperation:
        return None


def _source_numbers(*texts: str) -> set[Decimal]:
    return {Decimal(token) for text in texts for token in _SOURCE_NUMBER.findall(text)}


def cites_only_known_numbers(explanation: str, question: str, sql: str, summary: str) -> bool:
    """True when every number in the explanation is exactly (sign included) a number present
    in the question, the SQL or the result summary. Percentages and ratios ("12%", "3 vezes")
    are derived quantities and always rejected; so is any rounding of a known value."""
    known = _source_numbers(question, sql, summary)
    for match in _NUMBER.finditer(explanation):
        sign, token, derived = match.groups()
        value = _parse(sign, token)
        if derived or value is None or value not in known:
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
