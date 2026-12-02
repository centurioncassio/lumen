"""Question -> SQL -> validation -> bounded execution, with one self-correction (ADR-0007).

Never returns a number that did not come from the database: on failure the answer is
an explicit "could not answer" with no result.
"""

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

import duckdb

from lumen.chat.executor import QueryResult, QueryTimeoutError, execute_bounded
from lumen.chat.guard import UnsafeSQLError, validate_select
from lumen.chat.prompt import render_system_prompt
from lumen.llm.provider import LLMError, LLMProvider

MAX_ROWS: Final = 1000
TIMEOUT_S: Final = 10.0

_SQL_BLOCK = re.compile(r"```(?:sql)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)
_CLARIFY_PREFIX: Final = "CLARIFY:"


class AnswerStatus(StrEnum):
    ANSWERED = "answered"
    CLARIFY = "clarify"
    FAILED = "failed"


@dataclass(frozen=True)
class ChatAnswer:
    status: AnswerStatus
    sql: str | None = None
    result: QueryResult | None = None
    message: str | None = None
    attempts: int = 0


def extract_sql(completion: str) -> str:
    match = _SQL_BLOCK.search(completion)
    return (match.group(1) if match else completion).strip().rstrip(";").strip()


class ChatService:
    def __init__(
        self,
        provider: LLMProvider,
        connection: duckdb.DuckDBPyConnection,
        *,
        max_rows: int = MAX_ROWS,
        timeout_s: float = TIMEOUT_S,
    ) -> None:
        self._provider = provider
        self._connection = connection
        self._max_rows = max_rows
        self._timeout_s = timeout_s
        self._system = render_system_prompt(connection)

    def ask(self, question: str) -> ChatAnswer:
        user = question
        last_sql: str | None = None
        for attempt in (1, 2):
            try:
                completion = self._provider.complete(self._system, user).strip()
            except LLMError as error:
                return ChatAnswer(
                    AnswerStatus.FAILED, message=f"IA indisponível: {error}", attempts=attempt
                )
            if completion.upper().startswith(_CLARIFY_PREFIX):
                clarification = completion[len(_CLARIFY_PREFIX) :].strip()
                return ChatAnswer(AnswerStatus.CLARIFY, message=clarification, attempts=attempt)

            last_sql = extract_sql(completion)
            try:
                result = execute_bounded(
                    self._connection,
                    validate_select(last_sql),
                    max_rows=self._max_rows,
                    timeout_s=self._timeout_s,
                )
            except (UnsafeSQLError, QueryTimeoutError, duckdb.Error) as error:
                user = (
                    f"{question}\n\nYour previous SQL failed:\n```sql\n{last_sql}\n```\n"
                    f"Error: {error}\nReturn a corrected query following the rules."
                )
                continue
            return ChatAnswer(AnswerStatus.ANSWERED, sql=last_sql, result=result, attempts=attempt)

        return ChatAnswer(
            AnswerStatus.FAILED,
            sql=last_sql,
            message="Não consegui responder a essa pergunta com segurança.",
            attempts=2,
        )
