"""Retry for rate-limited calls: the provider's requested wait, else exponential backoff."""

import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from contextvars import ContextVar

from lumen.llm.provider import RateLimitError

# Longest wait the retry accepts; a provider asking for more is treated as quota exhausted.
MAX_WAIT_S = 60.0

# Called with the wait in seconds before each retry, e.g. to tell the user (see `notify_waits`).
_wait_listener: ContextVar[Callable[[float], None] | None] = ContextVar(
    "lumen_llm_wait_listener", default=None
)


@contextmanager
def notify_waits(listener: Callable[[float], None]) -> Generator[None]:
    """Call `listener(seconds)` before each rate-limit wait inside the block."""
    token = _wait_listener.set(listener)
    try:
        yield
    finally:
        _wait_listener.reset(token)


def with_backoff[T](
    call: Callable[[], T],
    *,
    attempts: int = 4,
    base_delay_s: float = 2.0,
    max_wait_s: float = MAX_WAIT_S,
    sleep: Callable[[float], None] | None = None,
) -> T:
    """Run `call`, retrying only on RateLimitError.

    The wait is the provider's `retry_after_s` when it sent one, else base, 2*base, 4*base, ...
    A requested wait above `max_wait_s` propagates the error at once (waiting would not help
    within a chat reply). Any other exception propagates immediately; the last
    RateLimitError propagates once attempts are exhausted.
    """
    pause = time.sleep if sleep is None else sleep
    for attempt in range(attempts - 1):
        try:
            return call()
        except RateLimitError as error:
            delay = error.retry_after_s
            if delay is None:
                delay = base_delay_s * 2**attempt
            elif delay > max_wait_s:
                raise
            listener = _wait_listener.get()
            if listener is not None:
                listener(delay)
            pause(delay)
    return call()
