"""Groq provider (free tier, OpenAI-compatible REST API). Backup to Gemini (ADR-0006)."""

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from lumen.llm.provider import LLMError, RateLimitError
from lumen.llm.retry import with_backoff

API_URL = "https://api.groq.com/openai/v1/chat/completions"
_HTTP_TOO_MANY_REQUESTS = 429
_TIMEOUT_S = 60.0

# Sends a JSON body with headers and returns the decoded JSON response.
Transport = Callable[[str, dict[str, str], dict[str, Any]], dict[str, Any]]


def _urllib_transport(url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST"
    )
    with urllib.request.urlopen(request, timeout=_TIMEOUT_S) as response:
        decoded: dict[str, Any] = json.loads(response.read())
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

    def _complete_once(self, system: str, user: str) -> str:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self._model,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        try:
            response = self._transport(API_URL, headers, body)
        except urllib.error.HTTPError as error:
            if error.code == _HTTP_TOO_MANY_REQUESTS:
                raise RateLimitError(str(error)) from error
            raise LLMError(str(error)) from error
        except (urllib.error.URLError, TimeoutError) as error:
            raise LLMError(str(error)) from error
        try:
            text = response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise LLMError(f"unexpected Groq response: {response!r}") from error
        if not isinstance(text, str) or not text:
            raise LLMError("Groq returned an empty response")
        return text
