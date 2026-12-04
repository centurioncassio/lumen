"""Groq provider (free tier, OpenAI-compatible REST API). Backup to Gemini (ADR-0006)."""

import json
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from typing import Any

from lumen.llm.conversation import AssistantTurn, Message, ToolCall, ToolSpec
from lumen.llm.provider import LLMError, RateLimitError
from lumen.llm.retry import with_backoff

API_URL = "https://api.groq.com/openai/v1/chat/completions"
_HTTP_TOO_MANY_REQUESTS = 429
_TIMEOUT_S = 60.0

# Sends a JSON body with headers and returns the decoded JSON response.
Transport = Callable[[str, dict[str, str], dict[str, Any]], dict[str, Any]]  # Any: HTTP JSON


def _urllib_transport(
    url: str,
    headers: dict[str, str],
    body: dict[str, Any],  # Any: HTTP JSON
) -> dict[str, Any]:  # Any: HTTP JSON
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST"
    )
    with urllib.request.urlopen(request, timeout=_TIMEOUT_S) as response:
        decoded: dict[str, Any] = json.loads(response.read())  # Any: HTTP JSON
        return decoded


class GroqProvider:
    def __init__(self, api_key: str, model: str, transport: Transport | None = None) -> None:
        self._api_key = api_key
        self._model = model
        self._transport = transport if transport is not None else _urllib_transport

    @property
    def name(self) -> str:
        return f"groq:{self._model}"

    def complete(self, system: str, user: str) -> str:
        return with_backoff(lambda: self._complete_once(system, user))

    def converse(
        self, system: str, messages: Sequence[Message], tools: Sequence[ToolSpec]
    ) -> AssistantTurn:
        body: dict[str, Any] = {  # Any: HTTP JSON
            "model": self._model,
            "temperature": 0.0,
            "messages": [{"role": "system", "content": system}, *_to_openai(messages)],
        }
        if tools:
            body["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters,
                    },
                }
                for t in tools
            ]
        return with_backoff(lambda: _to_turn(self._post(body)))

    def _complete_once(self, system: str, user: str) -> str:
        body = {
            "model": self._model,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        response = self._post(body)
        try:
            text = response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise LLMError(f"unexpected Groq response: {response!r}") from error
        if not isinstance(text, str) or not text:
            raise LLMError("Groq returned an empty response")
        return text

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:  # Any: HTTP JSON
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        try:
            return self._transport(API_URL, headers, body)
        except urllib.error.HTTPError as error:
            if error.code == _HTTP_TOO_MANY_REQUESTS:
                raise RateLimitError(str(error), _retry_after_s(error)) from error
            raise LLMError(str(error)) from error
        except (urllib.error.URLError, TimeoutError) as error:
            raise LLMError(str(error)) from error


def _retry_after_s(error: urllib.error.HTTPError) -> float | None:
    """The `Retry-After` header in seconds, if the 429 carried one."""
    value = error.headers.get("Retry-After") if error.headers is not None else None
    try:
        return float(value) if value is not None else None
    except ValueError:
        return None


def _call_id(call: ToolCall) -> str:
    """Groq always returns call ids; the fallback only covers calls built elsewhere."""
    return call.id or f"call_{call.name}"


def _to_openai(messages: Sequence[Message]) -> list[dict[str, Any]]:  # Any: HTTP JSON
    out: list[dict[str, Any]] = []  # Any: HTTP JSON
    for message in messages:
        if message.role == "user":
            out.append({"role": "user", "content": message.text})
        elif message.role == "assistant":
            entry: dict[str, Any] = {  # Any: HTTP JSON
                "role": "assistant",
                "content": message.text or None,
            }
            if message.tool_calls:
                entry["tool_calls"] = [
                    {
                        "id": _call_id(c),
                        "type": "function",
                        "function": {"name": c.name, "arguments": json.dumps(c.args)},
                    }
                    for c in message.tool_calls
                ]
            out.append(entry)
        else:
            assert message.call is not None and message.result is not None
            out.append(
                {
                    "role": "tool",
                    "tool_call_id": _call_id(message.call),
                    "content": message.result,
                }
            )
    return out


def _to_turn(response: dict[str, Any]) -> AssistantTurn:  # Any: HTTP JSON
    try:
        message = response["choices"][0]["message"]
        calls = tuple(
            ToolCall(
                name=c["function"]["name"],
                args=json.loads(c["function"]["arguments"] or "{}"),
                id=c.get("id"),
            )
            for c in message.get("tool_calls") or []
        )
        text = message.get("content") or ""
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
        raise LLMError(f"unexpected Groq response: {response!r}") from error
    if not text and not calls:
        raise LLMError("Groq returned an empty response")
    return AssistantTurn(text=text, tool_calls=calls)
