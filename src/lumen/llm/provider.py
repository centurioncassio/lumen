"""Provider-agnostic LLM contract."""

from collections.abc import Sequence
from typing import Protocol

from lumen.llm.conversation import AssistantTurn, Message, ToolSpec


class LLMError(Exception):
    """The provider could not produce a completion."""


class RateLimitError(LLMError):
    """The provider rejected the call for rate/quota reasons (HTTP 429). Retryable.

    `retry_after_s` is the wait the provider asked for, when it sent one.
    """

    def __init__(self, message: str, retry_after_s: float | None = None) -> None:
        super().__init__(message)
        self.retry_after_s = retry_after_s


class LLMProvider(Protocol):
    """Single text completion, and multi-turn conversation with tool calling (ADR-0014)."""

    @property
    def name(self) -> str: ...

    def complete(self, system: str, user: str) -> str: ...

    def converse(
        self, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> AssistantTurn:
        """Next assistant turn for a multi-turn conversation that may call `tools`."""
        ...
