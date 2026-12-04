"""Process-wide daily limit of free questions (#115)."""

import threading
from datetime import date

from lumen.chat.quota import DailyQuota


def test_consumes_up_to_the_limit_then_refuses() -> None:
    quota = DailyQuota(2, today=lambda: date(2026, 12, 4))

    assert [quota.try_consume() for _ in range(3)] == [True, True, False]


def test_new_utc_day_resets_the_count() -> None:
    day = [date(2026, 12, 4)]
    quota = DailyQuota(1, today=lambda: day[0])
    assert quota.try_consume()
    assert not quota.try_consume()

    day[0] = date(2026, 12, 5)

    assert quota.try_consume()
    assert not quota.try_consume()


def test_concurrent_sessions_never_exceed_the_limit() -> None:
    quota = DailyQuota(50, today=lambda: date(2026, 12, 4))
    granted: list[bool] = []
    lock = threading.Lock()
    start = threading.Barrier(16)

    def session() -> None:
        start.wait()
        for _ in range(20):
            ok = quota.try_consume()
            with lock:
                granted.append(ok)

    threads = [threading.Thread(target=session) for _ in range(16)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(granted) == 320
    assert sum(granted) == 50
