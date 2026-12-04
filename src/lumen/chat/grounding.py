"""Check that every number in a conversational answer comes from the tools (ADR-0014).

Accepted: a source number written exactly or rounded at the precision shown (truncated
only after "mais de", rounded up only after "quase", either way after "cerca de"),
scaled with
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
    r"(?<![\w.,])(-?)(\d{1,3}(?:\.\d{3})+(?!\d)(?:,\d+)?|\d+(?:[.,]\d+)?)"
    r"(?:\s*(%|por\s*cento)|\s+(mil|mi|milh[ãa]o|milh[õo]es|bi|bilh[ãa]o|bilh[õo]es)\b)?",
    re.IGNORECASE,
)
_SOURCE_NUMBER = re.compile(r"(?<![\w.-])-?\d+(?:\.\d+)?|\d+(?:\.\d+)?")
# ISO dates contribute only their year: day and month digits are not quantities.
_ISO_DATE = re.compile(r"\b(\d{4})-\d{2}(?:-\d{2})?(?:[T ][\d:.]+)?\b")
# Words that declare a bound: "mais de X" may truncate, "quase X" may round up.
_FLOOR_CUE = re.compile(
    r"(mais\s+de|acima\s+de|passou\s+de|superou|ultrapassou)\s*(r\$)?\s*$", re.I
)
_CEIL_CUE = re.compile(r"(quase|cerca\s+de\s+quase|perto\s+de)\s*(r\$)?\s*$", re.I)
# Declared approximation ("cerca de X"): within one unit either way.
_APPROX_CUE = re.compile(
    r"(cerca\s+de|aproximadamente|em\s+torno\s+de|por\s+volta\s+de|uns|umas)\s*(r\$)?\s*$", re.I
)


def _numbers_in(value: Any, found: set[Decimal]) -> None:  # Any: JSON payload
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, int | float | Decimal):
        found.add(Decimal(str(value)))
    elif isinstance(value, str):
        text = _ISO_DATE.sub(r"\1", value)
        found.update(Decimal(t) for t in _SOURCE_NUMBER.findall(text))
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


def _matches(value: Decimal, places: int, candidates: set[Decimal], before: str) -> bool:
    """Rounded at the precision shown (half a unit); truncated only after "mais de" and
    rounded up only after "quase". Any other difference is a different number."""
    quantum = Decimal(1).scaleb(-places)
    floor_ok = bool(_FLOOR_CUE.search(before))
    ceil_ok = bool(_CEIL_CUE.search(before))
    approx_ok = bool(_APPROX_CUE.search(before))
    for c in candidates:
        diff = c - value
        if abs(diff) <= quantum / 2 or (approx_ok and abs(diff) < quantum):
            return True
        if floor_ok and Decimal(0) <= diff < quantum:
            return True
        if ceil_ok and -quantum < diff <= Decimal(0):
            return True
    return False


def ungrounded_numbers(text: str, sources: set[Decimal]) -> list[str]:
    """Numbers in `text` that cannot be traced to `sources`, as written."""
    return [number for number, grounded in cited_numbers(text, sources) if not grounded]


def cited_numbers(text: str, sources: set[Decimal]) -> list[tuple[str, bool]]:
    """Each number in `text` (small integers excluded), as written, and whether it can be
    traced to `sources`."""
    cited: list[tuple[str, bool]] = []
    for match in _NUMBER.finditer(text):
        sign, token, percent, scale = match.groups()
        parsed = _parse(sign, token)
        if parsed is None:
            cited.append((match.group(0), False))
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
        before = text[max(0, match.start() - 25) : match.start()]
        cited.append((match.group(0).strip(), _matches(value, places, candidates, before)))
    return cited
