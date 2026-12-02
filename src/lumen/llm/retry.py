"""Retry with exponential backoff for rate-limited calls."""

import time
from collections.abc import Callable

from lumen.llm.provider import RateLimitError


def with_backoff[T](
    call: Callable[[], T],
    *,
    attempts: int = 4,
    base_delay_s: float = 2.0,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Run `call`, retrying only on RateLimitError with delays base, 2*base, 4*base, ...

    Any other exception propagates immediately; the last RateLimitError propagates
    once attempts are exhausted.
    """
    for attempt in range(attempts - 1):
        try:
            return call()
        except RateLimitError:
            sleep(base_delay_s * 2**attempt)
    return call()
