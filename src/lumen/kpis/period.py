"""Purchase-date period filter shared by every KPI (ADR-0011)."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Period:
    """Inclusive range of purchase dates. `None` bounds are open."""

    start: date | None = None
    end: date | None = None

    def params(self) -> list[date | None]:
        return [self.start, self.start, self.end, self.end]


ALL_TIME = Period()


# Use with `Period.params()`; `column` is the purchase date column.
def period_clause(column: str) -> str:
    return f"(? IS NULL OR {column} >= ?) AND (? IS NULL OR {column} <= ?)"
