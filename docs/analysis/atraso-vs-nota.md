# Atraso na entrega × nota do cliente

- **Pergunta:** quanto o atraso na entrega derruba a nota de review? ([ADR-0008](../adr/0008-escopo-ciencia-de-dados.md), issue #39)
- **Reproduzir:** `uv run python -m lumen.analysis` (lê `data/lumen.duckdb`).
- **Dados:** Olist completo, gerado em 2026-12-03.

## Método
- **Atraso** = data de entrega menos data prometida, em dias (`fct_orders.delivery_delay_days`).
- **Nota** = review mais recente do pedido (1 a 5).
- **Base:** pedidos entregues e avaliados.
- **Intervalo de confiança:** 95%, por aproximação normal (todas as faixas têm mais de 1.000 pedidos).
- **Teste:** Welch (z) comparando pedidos no prazo com pedidos atrasados.

## Resultado
| Faixa | Pedidos | Nota média | IC 95% | Notas 1-2 |
|---|---|---|---|---|
| No prazo ou antes | 89,448 | 4.29 | 4.28-4.30 | 9.3% |
| 1-3 dias de atraso | 1,852 | 3.29 | 3.22-3.36 | 32.1% |
| 4-7 dias de atraso | 1,748 | 2.10 | 2.03-2.17 | 67.7% |
| 8-14 dias de atraso | 1,447 | 1.67 | 1.61-1.73 | 80.1% |
| 15+ dias de atraso | 1,335 | 1.72 | 1.66-1.79 | 78.4% |

- No prazo: 4.29; atrasado: 2.27; diferença 2.02 (IC 95% 1.98-2.06).
- Teste de Welch: z = 100.8, p < 0.001.
- Base: 95,830 pedidos entregues e avaliados; 2,843 avaliados sem entrega ficaram de fora.

## Limitações
- **Correlação não é causalidade.** Pedidos atrasados podem se concentrar em certas regiões, vendedores ou categorias, e esses fatores também afetam a nota.
- A nota é dada só por quem avaliou, o que pode gerar viés de seleção.
- Ficam de fora os pedidos avaliados que não foram entregues (por exemplo, cancelados).
- A nota é uma escala ordinal (1 a 5). Tratá-la por média é uma simplificação usual.
- Com a amostra grande, o p-valor fica minúsculo. O que importa é o tamanho do efeito, ou seja, a diferença e o seu intervalo de confiança.
