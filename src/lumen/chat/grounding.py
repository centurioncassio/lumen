"""Check that every number in a conversational answer comes from the tools (ADR-0014).

Accepted: a source number written exactly, rounded or truncated at the precision shown
(within one unit of the last digit), scaled with
"mil"/"milhão"/"bilhão", or a ratio shown as a percentage. Rejected: anything else, such
as sums or differences the model computed itself. Integers up to 12 are always accepted
(months, rankings such as "top 5", "3 categorias").
"""

import json
import re
from decimal import Decimal, InvalidOperation
from typing import Any, Final

SMALL_INTEGER_MAX: Final = 12
_SCALES: Final = {
    "mil": Decimal(10) ** 3,
    "mi": Decimal(10) ** 6,
    "milhão": Decimal(10) ** 6,
    "milhao": Decimal(10) ** 6,
    "milhões": Decimal(10) ** 6,
    "milhoes": Decimal(10) ** 6,
    "bi": Decimal(10) ** 9,
    "bilhão": Decimal(10) ** 9,
    "bilhões": Decimal(10) ** 9,
}
_NUMBER = re.compile(
    r"(?<![\w.,])(-?)(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)"
    r"(?:\s*(%|por\s*cento)|\s+(mil|mi|milh[ãa]o|milh[õo]es|bi|bilh[ãa]o|bilh[õo]es)\b)?",
    re.IGNORECASE,
)
_SOURCE_NUMBER = re.compile(r"(?<![\w.-])-?\d+(?:\.\d+)?|\d+(?:\.\d+)?")


def _numbers_in(value: Any, found: set[Decimal]) -> None:
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, int | float | Decimal):
        found.add(Decimal(str(value)))
    elif isinstance(value, str):
        found.update(Decimal(t) for t in _SOURCE_NUMBER.findall(value))
    elif isinstance(value, dict):
        for item in value.values():
            _numbers_in(item, found)
    elif isinstance(value, list):
        found.add(Decimal(len(value)))
        for item in value:
            _numbers_in(item, found)


def source_numbers(tool_results: list[str], texts: list[str]) -> set[Decimal]:
    found: set[Decimal] = set()
    for result in tool_results:
        _numbers_in(json.loads(result), found)
    for text in texts:
        _numbers_in(text, found)
    return found


def _parse(sign: str, token: str) -> tuple[Decimal, int] | None:
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", token):
        token = token.replace(".", "")
    try:
        value = Decimal(sign + token.replace(",", "."))
    except InvalidOperation:
        return None
    exponent = value.as_tuple().exponent
    return value, -exponent if isinstance(exponent, int) and exponent < 0 else 0


def _matches(value: Decimal, places: int, candidates: set[Decimal]) -> bool:
    """Within one unit of the last digit shown: rounding, truncation ("mais de") or
    "quase" are fine; a different number is not."""
    quantum = Decimal(1).scaleb(-places)
    return any(abs(c - value) < quantum for c in candidates)


def ungrounded_numbers(text: str, sources: set[Decimal]) -> list[str]:
    """Numbers in `text` that cannot be traced to `sources`, as written."""
    bad: list[str] = []
    for match in _NUMBER.finditer(text):
        sign, token, percent, scale = match.groups()
        parsed = _parse(sign, token)
        if parsed is None:
            bad.append(match.group(0))
            continue
        value, places = parsed
        if percent:
            candidates = sources | {s * 100 for s in sources}
        elif scale:
            factor = _SCALES[scale.lower()]
            candidates = {s / factor for s in sources}
        else:
            if value == value.to_integral_value() and 0 <= value <= SMALL_INTEGER_MAX:
                continue
            candidates = sources
        if not _matches(value, places, candidates):
            bad.append(match.group(0).strip())
    return bad
