"""GeminiProvider with a stub client: no network; verifies the request and error mapping."""

import socket
import threading
from dataclasses import dataclass, field
from typing import Any, cast

import pytest
from google import genai
from google.genai import errors, types

from lumen.llm import gemini
from lumen.llm.gemini import GeminiProvider
from lumen.llm.provider import LLMError, RateLimitError


@dataclass
class _Response:
    text: str | None


@dataclass
class _Models:
    outcomes: list[Exception | str]
    requests: list[dict[str, Any]] = field(default_factory=list)

    def generate_content(self, **kwargs: Any) -> _Response:
        self.requests.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return _Response(outcome)


@dataclass
class _Client:
    models: _Models


def _provider(*outcomes: Exception | str) -> tuple[GeminiProvider, _Models]:
    models = _Models(list(outcomes))
    client = cast(genai.Client, _Client(models))
    return GeminiProvider(api_key="unused", model="test-model", client=client), models


def _api_error(code: int) -> errors.APIError:
    return errors.APIError(code, {"error": {"message": "x", "status": "X"}})


def test_sends_system_instruction_and_user_message() -> None:
    provider, models = _provider("SELECT 1")

    assert provider.complete("system rules", "question") == "SELECT 1"
    request = models.requests[0]
    assert request["model"] == "test-model"
    assert request["contents"] == "question"
    assert request["config"].system_instruction == "system rules"
    assert request["config"].temperature == 0.0


def test_rate_limit_is_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.sleep", lambda _: None)
    provider, models = _provider(_api_error(429), "SELECT 1")

    assert provider.complete("s", "u") == "SELECT 1"
    assert len(models.requests) == 2


def test_rate_limit_waits_the_retry_delay_from_the_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slept: list[float] = []
    monkeypatch.setattr("time.sleep", slept.append)
    body = {
        "error": {
            "code": 429,
            "status": "RESOURCE_EXHAUSTED",
            "details": [
                {"@type": "type.googleapis.com/google.rpc.QuotaFailure"},
                {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "34s"},
            ],
        }
    }
    provider, models = _provider(errors.APIError(429, body), "SELECT 1")

    assert provider.complete("s", "u") == "SELECT 1"
    assert slept == [34.0]
    assert len(models.requests) == 2


def test_other_api_errors_become_llm_error_without_retry() -> None:
    provider, models = _provider(_api_error(400))

    with pytest.raises(LLMError) as raised:
        provider.complete("s", "u")
    assert not isinstance(raised.value, RateLimitError)
    assert len(models.requests) == 1


def test_empty_response_is_an_error() -> None:
    provider, _ = _provider("")

    with pytest.raises(LLMError, match="empty"):
        provider.complete("s", "u")


def _real_client_at(monkeypatch: pytest.MonkeyPatch, base_url: str, timeout_ms: int) -> None:
    """The provider's own client, pointed at a local address, keeping its http options."""
    monkeypatch.setattr(gemini, "REQUEST_TIMEOUT_MS", timeout_ms)
    real_client = genai.Client

    def client(api_key: str, http_options: types.HttpOptions) -> genai.Client:
        options = types.HttpOptions(base_url=base_url, timeout=http_options.timeout)
        return real_client(api_key=api_key, http_options=options)

    monkeypatch.setattr(genai, "Client", client)


def test_unreachable_endpoint_is_an_llm_error(monkeypatch: pytest.MonkeyPatch) -> None:
    with socket.socket() as probe:  # a local port with nothing listening
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    _real_client_at(monkeypatch, f"http://127.0.0.1:{port}", 5_000)

    with pytest.raises(LLMError, match="unreachable"):
        GeminiProvider(api_key="unused", model="m").complete("system", "oi")


def test_silent_server_times_out_instead_of_hanging(monkeypatch: pytest.MonkeyPatch) -> None:
    with socket.socket() as server:  # accepts the connection and never answers
        server.bind(("127.0.0.1", 0))
        server.listen()
        _real_client_at(monkeypatch, f"http://127.0.0.1:{server.getsockname()[1]}", 300)
        outcome: list[BaseException] = []

        def call() -> None:
            try:
                GeminiProvider(api_key="unused", model="m").complete("system", "oi")
            except BaseException as error:  # collected for the assertion below
                outcome.append(error)

        worker = threading.Thread(target=call, daemon=True)
        worker.start()
        worker.join(timeout=10)

    assert not worker.is_alive(), "the request hung: no timeout"
    assert len(outcome) == 1 and isinstance(outcome[0], LLMError)
