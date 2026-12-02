import pytest

from lumen.llm.provider import LLMError, RateLimitError
from lumen.llm.retry import with_backoff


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
