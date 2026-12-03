import pytest

from lumen.llm.provider import LLMError, RateLimitError
from lumen.llm.retry import notify_waits, with_backoff


def test_retries_rate_limit_with_exponential_delays() -> None:
    delays: list[float] = []
    calls: list[int] = []

    def call() -> str:
        calls.append(1)
        if len(calls) < 3:
            raise RateLimitError("429")
        return "ok"

    assert with_backoff(call, attempts=4, base_delay_s=1.0, sleep=delays.append) == "ok"
    assert delays == [1.0, 2.0]


def test_gives_up_after_last_attempt() -> None:
    delays: list[float] = []
    calls: list[int] = []

    def call() -> str:
        calls.append(1)
        raise RateLimitError("429")

    with pytest.raises(RateLimitError):
        with_backoff(call, attempts=3, base_delay_s=1.0, sleep=delays.append)
    assert delays == [1.0, 2.0]
    assert len(calls) == 3


def test_does_not_retry_other_errors() -> None:
    delays: list[float] = []

    def call() -> str:
        raise LLMError("bad request")

    with pytest.raises(LLMError, match="bad request"):
        with_backoff(call, sleep=delays.append)
    assert delays == []


def test_waits_the_delay_the_provider_asked_for() -> None:
    delays: list[float] = []
    calls: list[int] = []

    def call() -> str:
        calls.append(1)
        if len(calls) == 1:
            raise RateLimitError("429", retry_after_s=34.0)
        return "ok"

    assert with_backoff(call, sleep=delays.append) == "ok"
    assert delays == [34.0]
    assert len(calls) == 2


def test_requested_wait_above_the_cap_gives_up_at_once() -> None:
    delays: list[float] = []

    def call() -> str:
        raise RateLimitError("429", retry_after_s=3600.0)

    with pytest.raises(RateLimitError):
        with_backoff(call, max_wait_s=60.0, sleep=delays.append)
    assert delays == []


def test_listener_is_told_each_wait() -> None:
    heard: list[float] = []
    calls: list[int] = []

    def call() -> str:
        calls.append(1)
        if len(calls) == 1:
            raise RateLimitError("429", retry_after_s=34.0)
        return "ok"

    with notify_waits(heard.append):
        with_backoff(call, sleep=lambda _s: None)
    with_backoff(call, sleep=lambda _s: None)
    assert heard == [34.0]
