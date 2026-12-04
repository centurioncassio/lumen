"""Provider-agnostic multi-turn conversation with tool calling (ADR-0014)."""

import json
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Role = Literal["user", "assistant", "tool"]


@dataclass(frozen=True)
class ToolSpec:
    """A function the model may call; `parameters` is a JSON Schema object."""

    name: str
    description: str
    parameters: dict[str, Any]  # Any: LLM JSON


@dataclass(frozen=True)
class ToolCall:
    name: str
    args: dict[str, Any]  # Any: LLM JSON
    id: str | None = None
    # Opaque provider token that must be echoed back with the call (Gemini thought signature).
    signature: str | None = None


@dataclass(frozen=True)
class Message:
    role: Role
    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    # For role="tool": the call being answered and its JSON result.
    call: ToolCall | None = None
    result: str | None = None

    @staticmethod
    def user(text: str) -> "Message":
        return Message("user", text)

    @staticmethod
    def assistant(text: str, tool_calls: tuple[ToolCall, ...] = ()) -> "Message":
        return Message("assistant", text, tool_calls)

    @staticmethod
    def tool(call: ToolCall, result: str) -> "Message":
        return Message("tool", call=call, result=result)


@dataclass(frozen=True)
class AssistantTurn:
    """The model's next step: text, tool calls, or both."""

    text: str = ""
    tool_calls: tuple[ToolCall, ...] = field(default_factory=tuple)


def dump_request(system: str, messages: list[Message], tools: list[ToolSpec]) -> str:
    """Stable serialization of a conversation request, used as a cache/recording key part."""
    return json.dumps(
        {
            "system": system,
            "messages": [asdict(m) for m in messages],
            "tools": [asdict(t) for t in tools],
        },
        ensure_ascii=False,
        sort_keys=True,
    )


def dump_turn(turn: AssistantTurn) -> str:
    return json.dumps(asdict(turn), ensure_ascii=False, sort_keys=True)


def load_turn(data: str) -> AssistantTurn:
    raw = json.loads(data)
    return AssistantTurn(
        text=raw["text"], tool_calls=tuple(ToolCall(**c) for c in raw["tool_calls"])
    )
