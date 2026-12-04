"""Process-wide daily limit of free questions for the public demo (ADR-0013, #115)."""

import threading
from collections.abc import Callable
from datetime import UTC, date, datetime


def _utc_today() -> date:
    return datetime.now(UTC).date()


class DailyQuota:
    """Counts free questions per UTC day; safe to share between sessions (threads)."""

    def __init__(self, limit: int, today: Callable[[], date] = _utc_today) -> None:
        self.limit = limit
        self._today = today
        self._lock = threading.Lock()
        self._day: date | None = None
        self._used = 0

    def try_consume(self) -> bool:
        """Spend one question of today's limit; False when it is exhausted."""
        with self._lock:
            day = self._today()
            if day != self._day:
                self._day = day
                self._used = 0
            if self._used >= self.limit:
                return False
            self._used += 1
            return True
