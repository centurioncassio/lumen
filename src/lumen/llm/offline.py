"""Offline demo mode (ADR-0006): replay recorded real completions, never touch the network."""

from collections.abc import Sequence

from lumen.llm.conversation import (
    AssistantTurn,
    Message,
    ToolSpec,
    dump_request,
    dump_turn,
    load_turn,
)
from lumen.llm.provider import LLMError, LLMProvider
from lumen.llm.store import ResponseStore, request_key


class NotRecordedError(LLMError):
    """No recording matches the request."""


class OfflineProvider:
    """Answers only requests recorded earlier; anything else is an LLMError."""

    def __init__(self, recordings: ResponseStore) -> None:
        self._recordings = recordings

    @property
    def name(self) -> str:
        return "offline"

    def complete(self, system: str, user: str) -> str:
        recorded = self._recordings.get(request_key(system, user))
        if recorded is None:
            raise NotRecordedError("modo offline: não há resposta gravada para esta pergunta")
        return recorded

    def converse(
        self, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> AssistantTurn:
        key = request_key("converse", dump_request(system, list(messages), list(tools)))
        recorded = self._recordings.get(key)
        if recorded is None:
            raise NotRecordedError("modo offline: não há resposta gravada para esta conversa")
        return load_turn(recorded)


class RecordingProvider:
    """Delegates to a real provider and stores each completion for later offline replay."""

    def __init__(self, inner: LLMProvider, recordings: ResponseStore) -> None:
        self._inner = inner
        self._recordings = recordings

    @property
    def name(self) -> str:
        return self._inner.name

    def complete(self, system: str, user: str) -> str:
        completion = self._inner.complete(system, user)
        self._recordings.put(request_key(system, user), completion)
        return completion

    def converse(
        self, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> AssistantTurn:
        turn = self._inner.converse(system, messages, tools)
        key = request_key("converse", dump_request(system, list(messages), list(tools)))
        self._recordings.put(key, dump_turn(turn))
        return turn
