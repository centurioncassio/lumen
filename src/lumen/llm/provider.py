"""Provider-agnostic LLM contract."""

from typing import Protocol


class LLMError(Exception):
    """The provider could not produce a completion."""


class RateLimitError(LLMError):
    """The provider rejected the call for rate/quota reasons (HTTP 429). Retryable."""


class LLMProvider(Protocol):
    """Single text completion: a system instruction plus one user message."""

    @property
    def name(self) -> str: ...

    def complete(self, system: str, user: str) -> str: ...
