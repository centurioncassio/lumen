"""GroqProvider with a stub transport: no network; verifies the request and error mapping."""

import io
import urllib.error
from email.message import Message
from typing import Any

import pytest

from lumen.llm.groq import API_URL, GroqProvider
from lumen.llm.provider import LLMError, RateLimitError


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(API_URL, code, "error", Message(), io.BytesIO(b""))


class _Transport:
    def __init__(self, outcomes: list[Exception | dict[str, Any]]) -> None:
        self.outcomes = outcomes
        self.requests: list[tuple[str, dict[str, str], dict[str, Any]]] = []

    def __call__(self, url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
        self.requests.append((url, headers, body))
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def _ok(text: str) -> dict[str, Any]:
    return {"choices": [{"message": {"content": text}}]}


def test_sends_system_and_user_messages_and_returns_text() -> None:
    transport = _Transport([_ok("SELECT 1")])
    provider = GroqProvider("key", "model-x", transport=transport)

    assert provider.complete("sys", "q") == "SELECT 1"
    assert provider.name == "groq:model-x"
    url, headers, body = transport.requests[0]
    assert url == API_URL
    assert headers["Authorization"] == "Bearer key"
    assert body["model"] == "model-x"
    assert body["temperature"] == 0.0
    assert body["messages"] == [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "q"},
    ]


def test_retries_on_429_then_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.sleep", lambda _s: None)
    transport = _Transport([_http_error(429), _ok("SELECT 1")])

    assert GroqProvider("k", "m", transport=transport).complete("s", "q") == "SELECT 1"
    assert len(transport.requests) == 2


def test_429_waits_the_retry_after_header(monkeypatch: pytest.MonkeyPatch) -> None:
    slept: list[float] = []
    monkeypatch.setattr("time.sleep", slept.append)
    headers = Message()
    headers["Retry-After"] = "7"
    error = urllib.error.HTTPError(API_URL, 429, "error", headers, io.BytesIO(b""))
    transport = _Transport([error, _ok("SELECT 1")])

    assert GroqProvider("k", "m", transport=transport).complete("s", "q") == "SELECT 1"
    assert slept == [7.0]


def test_persistent_429_raises_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.sleep", lambda _s: None)
    transport = _Transport([_http_error(429)] * 4)

    with pytest.raises(RateLimitError):
        GroqProvider("k", "m", transport=transport).complete("s", "q")


@pytest.mark.parametrize(
    "outcome",
    [_http_error(500), urllib.error.URLError("down"), {"choices": []}, _ok("")],
)
def test_other_failures_are_llm_errors(outcome: Exception | dict[str, Any]) -> None:
    with pytest.raises(LLMError):
        GroqProvider("k", "m", transport=_Transport([outcome])).complete("s", "q")
