# ADR-0011 — Definição dos KPIs do dashboard

- **Status:** Aceito
- **Data:** 2026-12-03
- **Decisor:** Responsável técnico
- **Issue:** #35

## Contexto
O dashboard ganha ticket médio, pedidos por período, top categorias, % de atraso, nota média e receita por estado. Cada um precisa de uma regra única, reutilizada pelo dashboard e pelo chat.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| **Tudo na regra da receita (ADR-0010); a nota média inclui cancelados** | Uma regra só; a nota reflete toda a experiência do cliente | A nota usa um filtro diferente dos demais |
| Nota média também sem cancelados | Filtro 100% uniforme | Esconde clientes insatisfeitos |
| % de atraso pelo mês da entrega | Mais fiel à operação | Inconsistente com o filtro de período |

## Decisão
O período é sempre o da **data de compra** (`purchase_date`, intervalo inclusivo).
| KPI | Definição |
|---|---|
| Receita, pedidos | ADR-0010: `order_value` dos pedidos que não são `canceled`/`unavailable` |
| Ticket médio | Receita ÷ pedidos (mesmo filtro) |
| Top categorias | Soma de preço + frete dos itens, por categoria, mesmo filtro |
| Receita por estado | Receita por `customer_state`, mesmo filtro |
| % de atraso | Pedidos entregues após a data prometida ÷ pedidos entregues |
| Nota média | Média de `review_score` de todos os pedidos avaliados, inclusive cancelados |

## Consequências
- As regras ficam em `lumen.kpis`, e cada uma tem um teste de valor conhecido na amostra.
