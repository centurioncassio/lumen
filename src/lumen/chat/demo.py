"""Hybrid chat for the public demo (ADR-0013): recordings first, then the real provider.

A question answered entirely from recordings is free. Any other question goes to the real
provider and counts against a per-session limit and a process-wide daily limit; past either
limit, or with no real provider, the chat says so and suggests the example questions, without
calling the provider.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

import duckdb

from lumen.chat.assistant import AssistantReply, ChatAssistant, ReplyStatus
from lumen.chat.quota import DailyQuota
from lumen.llm.conversation import AssistantTurn, Message, ToolSpec
from lumen.llm.offline import NotRecordedError
from lumen.llm.provider import LLMProvider

LIMIT_REACHED: Final = (
    "Você atingiu o limite de {limit} perguntas livres desta sessão. As perguntas de exemplo "
    "continuam respondendo: {examples}."
)
DAILY_LIMIT_REACHED: Final = (
    "A demo atingiu o limite diário de perguntas livres. Tente de novo amanhã; as perguntas "
    "de exemplo continuam respondendo: {examples}."
)
AI_UNAVAILABLE: Final = (
    "A IA não está disponível nesta demo agora. As perguntas de exemplo continuam "
    "respondendo: {examples}."
)


class _MissTracker:
    """Wraps the offline provider and remembers whether a request had no recording."""

    def __init__(self, inner: LLMProvider) -> None:
        self._inner = inner
        self.missed = False

    @property
    def name(self) -> str:
        return self._inner.name

    def complete(self, system: str, user: str) -> str:
        try:
            return self._inner.complete(system, user)
        except NotRecordedError:
            self.missed = True
            raise

    def converse(
        self, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> AssistantTurn:
        try:
            return self._inner.converse(system, messages, tools)
        except NotRecordedError:
            self.missed = True
            raise


@dataclass(frozen=True)
class DemoReply:
    reply: AssistantReply
    # True when the question went to the real provider (one free question spent).
    used_free_question: bool


class HybridChat:
    def __init__(
        self,
        connection: duckdb.DuckDBPyConnection,
        offline: LLMProvider,
        real: LLMProvider | None,
        free_questions: int,
        examples: Sequence[str],
        daily_quota: DailyQuota,
    ) -> None:
        self._offline = _MissTracker(offline)
        self._recorded = ChatAssistant(self._offline, connection)
        self._real = ChatAssistant(real, connection) if real is not None else None
        self._free_questions = free_questions
        self._daily_quota = daily_quota
        self._examples = "; ".join(f'"{q}"' for q in examples)

    def respond(self, history: Sequence[Message], question: str, free_used: int) -> DemoReply:
        recorded = self._from_recordings(history, question)
        if recorded is not None:
            return DemoReply(recorded, used_free_question=False)
        if self._real is None:
            return self._refuse(history, question, AI_UNAVAILABLE.format(examples=self._examples))
        if free_used >= self._free_questions:
            message = LIMIT_REACHED.format(limit=self._free_questions, examples=self._examples)
            return self._refuse(history, question, message)
        if not self._daily_quota.try_consume():
            message = DAILY_LIMIT_REACHED.format(examples=self._examples)
            return self._refuse(history, question, message)
        return DemoReply(self._real.respond(history, question), used_free_question=True)

    def _from_recordings(self, history: Sequence[Message], question: str) -> AssistantReply | None:
        """The recorded reply, with the conversation so far; else None.

        Example questions are recorded as a conversation's first question, so after other
        questions they are replayed without the earlier history and appended to it.
        """
        attempts: list[Sequence[Message]] = [history, []] if history else [history]
        for context in attempts:
            self._offline.missed = False
            reply = self._recorded.respond(context, question)
            if not self._offline.missed:
                if context:
                    return reply
                return AssistantReply(
                    reply.status, reply.text, reply.runs, [*history, *reply.history]
                )
        return None

    @staticmethod
    def _refuse(history: Sequence[Message], question: str, message: str) -> DemoReply:
        reply = AssistantReply(ReplyStatus.FAILED, message, [], [*history, Message.user(question)])
        return DemoReply(reply, used_free_question=False)
