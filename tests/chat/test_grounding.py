"""Grounding of conversational numbers: rounding, scale words and % allowed; math is not."""

import json
from decimal import Decimal

import pytest

from lumen.chat.grounding import source_numbers, ungrounded_numbers

RESULTS = [
    json.dumps(
        {"receita": 15735527.03, "pedidos": 98207, "ticket_medio": 160.23, "taxa_atraso_pct": 6.77}
    ),
    json.dumps(
        [{"mes": "2017-11", "receita": 1172191.68}, {"mes": "2017-12", "receita": 861526.77}]
    ),
]
SOURCES = source_numbers(RESULTS, ["Como está a empresa em 2017?"])


@pytest.mark.parametrize(
    "text",
    [
        "A receita foi de R$ 15.735.527,03 em 98.207 pedidos.",
        "Faturamos cerca de R$ 15,7 milhões, com ticket médio de R$ 160,23.",
        "O ticket médio ficou em R$ 160.",
        "A taxa de atraso é de 6,77% (quase 7%).",
        "Novembro de 2017 foi o melhor mês, com R$ 1,17 milhão.",
        "Olá! Posso ajudar com os 3 principais pontos.",
        "Dezembro teve R$ 862 mil.",
        "Novembro passou de R$ 1,1 milhão.",  # declared truncation
        "Novembro somou mais de R$ 1.172.191,6.",  # declared truncation
        "Novembro teve cerca de R$ 1,1 milhão.",  # declared approximation
    ],
)
def test_grounded(text: str) -> None:
    assert ungrounded_numbers(text, SOURCES) == []


@pytest.mark.parametrize(
    ("text", "bad"),
    [
        ("Nov e dez somaram R$ 2.033.718,45.", "2.033.718,45"),  # computed sum
        ("A receita cresceu 36% de dezembro para novembro.", "36%"),  # computed variation
        ("O ticket médio foi R$ 180,00.", "180,00"),  # invented
        ("Faturamos R$ 20,2 milhões.", "20,2 milhões"),  # the fan-out number from the bug
        ("Foram 98.208 pedidos.", "98.208"),  # off by one
        ("Novembro somou R$ 1,1 milhão.", "1,1 milhão"),  # truncation without a cue
        ("A receita cresceu 11%.", "11%"),  # the month of "2017-11" is not a quantity
    ],
)
def test_ungrounded(text: str, bad: str) -> None:
    assert bad in ungrounded_numbers(text, SOURCES)


def test_dot_decimal_with_many_places_is_not_read_as_thousands() -> None:
    """ "4.086386" is a decimal written with a dot, not 4086 followed by digits."""
    sources = source_numbers([json.dumps({"nota": 4.086386346822333})], [])

    assert ungrounded_numbers("A nota foi 4.086386346822333.", sources) == []
    assert ungrounded_numbers("A receita foi 1.234,56.", {Decimal("1234.56")}) == []
