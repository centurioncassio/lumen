"""Deterministic provider for tests: canned answers, no network."""

from collections.abc import Callable
from dataclasses import dataclass, field

from lumen.llm.provider import LLMError

Responder = Callable[[str, str], str]


@dataclass
class FakeLLMProvider:
    """Answers with `responder(system, user)`, or pops `responses` in order. Records calls."""

    responses: list[str] = field(default_factory=list)
    responder: Responder | None = None
    calls: list[tuple[str, str]] = field(default_factory=list)

    @property
    def name(self) -> str:
        return "fake"

    def complete(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        if self.responder is not None:
            return self.responder(system, user)
        if not self.responses:
            raise LLMError("FakeLLMProvider has no response left")
        return self.responses.pop(0)
