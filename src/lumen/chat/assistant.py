"""Conversational assistant (ADR-0014): tool-calling loop with grounded numbers.

The model answers in plain Portuguese and gets every number from `ChatTools`. A reply
quoting a number the tools did not return gets one rewrite request; if it still does,
the assistant says it could not answer safely instead of showing an invented number.
"""

import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from importlib import resources
from typing import Final

import duckdb

from lumen.chat.grounding import source_numbers, ungrounded_numbers
from lumen.chat.tools import ChatTools, ToolRun
from lumen.llm.conversation import Message
from lumen.llm.provider import LLMError, LLMProvider, RateLimitError

PROMPT_VERSION: Final = "assistant_v1"
MAX_TOOL_ROUNDS: Final = 5
COULD_NOT_ANSWER: Final = "Não consegui responder com segurança. Pode reformular a pergunta?"
AI_UNAVAILABLE: Final = "A IA está indisponível no momento. Tente de novo em instantes."
AI_RATE_LIMITED: Final = (
    "A IA atingiu o limite de uso do plano gratuito. Tente de novo em instantes."
)

_log = logging.getLogger(__name__)


class ReplyStatus(StrEnum):
    ANSWERED = "answered"
    FAILED = "failed"


@dataclass(frozen=True)
class AssistantReply:
    status: ReplyStatus
    text: str
    runs: list[ToolRun] = field(default_factory=list)
    # Full conversation after this reply, to pass back as `history` on the next question.
    history: list[Message] = field(default_factory=list)


def render_system_prompt(connection: duckdb.DuckDBPyConnection) -> str:
    bounds = connection.execute(
        "SELECT min(date_day), max(date_day) FROM marts.dim_date"
    ).fetchone()
    if bounds is None:
        raise RuntimeError("marts.dim_date is empty")
    template = (resources.files("lumen.chat") / "prompts" / f"{PROMPT_VERSION}.md").read_text(
        encoding="utf-8"
    )
    return template.format(first_day=bounds[0], last_day=bounds[1])


class ChatAssistant:
    def __init__(self, provider: LLMProvider, connection: duckdb.DuckDBPyConnection) -> None:
        self._provider = provider
        self._tools = ChatTools(connection)
        self._system = render_system_prompt(connection)

    def respond(self, history: Sequence[Message], question: str) -> AssistantReply:
        messages = [*history, Message.user(question)]
        runs: list[ToolRun] = []
        # A rejected answer and the rewrite request go to the model but not to the history.
        correction: list[Message] = []
        corrected = False
        try:
            for _ in range(MAX_TOOL_ROUNDS + 2):
                turn = self._provider.converse(
                    self._system, [*messages, *correction], self._tools.specs
                )
                if turn.tool_calls:
                    correction = []  # the model is acting on it; keep message order valid
                    messages.append(Message.assistant(turn.text, turn.tool_calls))
                    for call in turn.tool_calls:
                        run = self._tools.run(call)
                        runs.append(run)
                        messages.append(Message.tool(call, run.result))
                    continue
                text = turn.text.strip()
                bad = ungrounded_numbers(text, self._sources(messages, self._system))
                if not bad:
                    messages.append(Message.assistant(text))
                    return AssistantReply(ReplyStatus.ANSWERED, text, runs, messages)
                if corrected:
                    break
                corrected = True
                correction = [
                    Message.assistant(text),
                    Message.user(
                        "Sua resposta citou números que não vieram das ferramentas: "
                        f"{', '.join(bad)}. Reescreva usando só números devolvidos pelas "
                        "ferramentas (chame-as se precisar), sem calcular valores novos."
                    ),
                ]
        except LLMError as error:
            # The provider's raw message stays in the server log, not on the user's screen.
            _log.warning("LLM call failed (%s): %s", self._provider.name, error)
            return AssistantReply(
                ReplyStatus.FAILED,
                AI_RATE_LIMITED if isinstance(error, RateLimitError) else AI_UNAVAILABLE,
                runs,
                [*history, Message.user(question)],
            )
        return AssistantReply(
            ReplyStatus.FAILED, COULD_NOT_ANSWER, runs, [*history, Message.user(question)]
        )

    @staticmethod
    def _sources(messages: Sequence[Message], system: str) -> set[Decimal]:
        """Successful tool results, the user's words, the arguments of successful calls and
        the system prompt (data range). A failed call is not a source: neither its error
        text (which may echo the rejected value) nor its arguments, otherwise a number the
        model invents could be grounded by passing it as a bad argument."""
        tool_messages = [m for m in messages if m.role == "tool" and m.result is not None]
        failed = [m.call for m in tool_messages if _is_error(m.result)]
        results = [m.result for m in tool_messages if not _is_error(m.result)]
        texts = [system, *(m.text for m in messages if m.role == "user")]
        texts += [json.dumps(c.args) for m in messages for c in m.tool_calls if c not in failed]
        return source_numbers([r for r in results if r is not None], texts)


def _is_error(result: str | None) -> bool:
    """Tool results are JSON; failures are {"erro": ...} (see ChatTools.run)."""
    if result is None:
        return False
    payload = json.loads(result)
    return isinstance(payload, dict) and "erro" in payload
