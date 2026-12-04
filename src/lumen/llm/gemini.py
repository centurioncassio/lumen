"""Google Gemini provider (free tier). Check current limits on the provider site."""

import base64
import json
from collections.abc import Callable, Sequence
from typing import Any

import httpx2
from google import genai
from google.genai import errors, types

from lumen.llm.conversation import AssistantTurn, Message, ToolCall, ToolSpec
from lumen.llm.provider import LLMError, RateLimitError
from lumen.llm.retry import with_backoff

_HTTP_TOO_MANY_REQUESTS = 429
# Per-request limit; the SDK default is no timeout at all. Replies take a few seconds.
REQUEST_TIMEOUT_MS = 30_000


def _to_contents(messages: Sequence[Message]) -> list[types.Content]:
    """Map the conversation to Gemini contents; consecutive tool results share one content."""
    contents: list[types.Content] = []
    for message in messages:
        if message.role == "user":
            contents.append(types.Content(role="user", parts=[types.Part(text=message.text)]))
        elif message.role == "assistant":
            parts = [types.Part(text=message.text)] if message.text else []
            parts += [
                types.Part(
                    function_call=types.FunctionCall(id=c.id, name=c.name, args=c.args),
                    thought_signature=base64.b64decode(c.signature) if c.signature else None,
                )
                for c in message.tool_calls
            ]
            contents.append(types.Content(role="model", parts=parts))
        else:
            assert message.call is not None and message.result is not None
            part = types.Part(
                function_response=types.FunctionResponse(
                    id=message.call.id,
                    name=message.call.name,
                    response={"result": json.loads(message.result)},
                )
            )
            previous = contents[-1] if contents else None
            if previous is not None and previous.parts and previous.parts[0].function_response:
                previous.parts.append(part)
            else:
                contents.append(types.Content(role="user", parts=[part]))
    return contents


def _to_turn(response: types.GenerateContentResponse) -> AssistantTurn:
    candidate = response.candidates[0] if response.candidates else None
    parts = candidate.content.parts if candidate and candidate.content else None
    if not parts:
        raise LLMError("Gemini returned an empty response")
    text = "".join(p.text for p in parts if p.text and not p.thought)
    calls = tuple(
        ToolCall(
            name=p.function_call.name or "",
            args=dict(p.function_call.args or {}),
            id=p.function_call.id,
            signature=base64.b64encode(p.thought_signature).decode()
            if p.thought_signature
            else None,
        )
        for p in parts
        if p.function_call
    )
    if not text and not calls:
        raise LLMError("Gemini returned an empty response")
    return AssistantTurn(text=text, tool_calls=calls)


class GeminiProvider:
    def __init__(self, api_key: str, model: str, client: genai.Client | None = None) -> None:
        self._model = model
        self._client = (
            client
            if client is not None
            else genai.Client(
                api_key=api_key, http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS)
            )
        )

    @property
    def name(self) -> str:
        return f"gemini:{self._model}"

    def complete(self, system: str, user: str) -> str:
        return with_backoff(lambda: self._complete_once(system, user))

    def converse(
        self, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> AssistantTurn:
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.0,
            tools=[
                types.Tool(
                    function_declarations=[
                        types.FunctionDeclaration(
                            name=t.name,
                            description=t.description,
                            parameters_json_schema=t.parameters,
                        )
                        for t in tools
                    ]
                )
            ]
            if tools
            else None,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        contents = _to_contents(messages)
        return with_backoff(lambda: _to_turn(self._generate(contents, config)))

    def _generate(
        self,
        contents: Any,  # Any: untyped SDK object
        config: types.GenerateContentConfig,
    ) -> Any:  # Any: untyped SDK object
        return self._call(
            lambda: self._client.models.generate_content(
                model=self._model, contents=contents, config=config
            )
        )

    def _complete_once(self, system: str, user: str) -> str:
        response = self._call(
            lambda: self._client.models.generate_content(
                model=self._model,
                contents=user,
                config=types.GenerateContentConfig(system_instruction=system, temperature=0.0),
            )
        )
        if not response.text:
            raise LLMError("Gemini returned an empty response")
        text: str = response.text
        return text

    @staticmethod
    def _call(request: Callable[[], Any]) -> Any:  # Any: untyped SDK object
        try:
            return request()
        except errors.APIError as error:
            if error.code == _HTTP_TOO_MANY_REQUESTS:
                raise RateLimitError(str(error), _retry_delay_s(error.details)) from error
            raise LLMError(str(error)) from error
        except httpx2.TransportError as error:  # SDK transport: no network, timeout, TLS
            raise LLMError(f"Gemini unreachable: {error!r}") from error


def _retry_delay_s(details: Any) -> float | None:  # Any: untyped SDK object
    """The `retryDelay` of the google.rpc.RetryInfo in a 429 body (e.g. "34s"), if any."""
    try:
        entries = details["error"]["details"]
        for entry in entries:
            if str(entry.get("@type", "")).endswith("google.rpc.RetryInfo"):
                return float(str(entry["retryDelay"]).removesuffix("s"))
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    return None
