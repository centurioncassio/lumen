"""Response cache (ADR-0006): the same request to the same provider is answered once."""

import logging
from collections.abc import Sequence

from lumen.llm.conversation import (
    AssistantTurn,
    Message,
    ToolSpec,
    dump_request,
    dump_turn,
    load_turn,
)
from lumen.llm.provider import LLMProvider
from lumen.llm.store import ResponseStore, request_key

_log = logging.getLogger(__name__)


class CachingProvider:
    def __init__(self, inner: LLMProvider, cache: ResponseStore) -> None:
        self._inner = inner
        self._cache = cache

    @property
    def name(self) -> str:
        return self._inner.name

    def complete(self, system: str, user: str) -> str:
        key = request_key(self._inner.name, system, user)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        completion = self._inner.complete(system, user)
        self._put(key, completion)
        return completion

    def converse(
        self, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> AssistantTurn:
        request = dump_request(system, list(messages), list(tools))
        key = request_key(self._inner.name, "converse", request)
        cached = self._cache.get(key)
        if cached is not None:
            return load_turn(cached)
        turn = self._inner.converse(system, messages, tools)
        self._put(key, dump_turn(turn))
        return turn

    def _put(self, key: str, value: str) -> None:
        try:
            self._cache.put(key, value)
        except OSError:
            _log.warning(
                "Could not write the LLM cache; serving the completion uncached", exc_info=True
            )
