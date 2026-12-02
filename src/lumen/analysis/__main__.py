"""Print the delay x review analysis as Markdown: `uv run python -m lumen.analysis`."""

from lumen.analysis.delay_review import DelayReviewResult, analyze
from lumen.settings import duckdb_path, open_readonly


def to_markdown(result: DelayReviewResult) -> str:
    c = result.comparison
    lines = [
        "| Faixa | Pedidos | Nota média | IC 95% | Notas 1-2 |",
        "|---|---|---|---|---|",
        *(
            f"| {b.label} | {b.orders:,} | {b.mean_score:.2f} | "
            f"{b.ci_low:.2f}-{b.ci_high:.2f} | {b.low_score_share:.1%} |"
            for b in result.bands
        ),
        "",
        f"- No prazo: {c.on_time_mean:.2f}; atrasado: {c.late_mean:.2f}; "
        f"diferença {c.difference:.2f} (IC 95% {c.ci_low:.2f}-{c.ci_high:.2f}).",
        f"- Teste de Welch: z = {c.z:.1f}, "
        + ("p < 0.001." if c.p_value < 0.001 else f"p = {c.p_value:.3f}."),
        f"- Base: {result.orders:,} pedidos entregues e avaliados; "
        f"{result.excluded_undelivered:,} avaliados sem entrega ficaram de fora.",
    ]
    return "\n".join(lines)


def main() -> None:
    with open_readonly(duckdb_path()) as connection:
        print(to_markdown(analyze(connection)))


if __name__ == "__main__":
    main()
