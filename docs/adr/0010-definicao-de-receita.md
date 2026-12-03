# ADR-0010 — Definição de receita para os KPIs

- **Status:** Aceito (confirmado pelo responsável técnico em 2026-12-03)
- **Data:** 2026-12-03
- **Decisor:** Agente, por delegação noturna do responsável técnico
- **Issue:** #23

## Contexto
O `fct_orders` tem dois valores por pedido que não coincidem em 1.076 dos 99.441 pedidos:
- `order_value`: soma de preço + frete dos itens (o valor da venda);
- `payment_value`: soma dos pagamentos, que inclui juros de parcelamento e vouchers e existe até para pedidos sem itens (ex.: `unavailable`: R$ 2.140 em itens vs. R$ 126.480 em pagamentos).

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| **Itens + frete, excluindo `canceled` e `unavailable`** | Valor da venda, sem efeitos financeiros; exclui o que não foi vendido de fato | Ignora juros recebidos |
| Soma de pagamentos | O que entrou no caixa | Mistura juros e vouchers e conta pedidos que não existiram |
| Itens + frete de todos os status | Simples | Conta pedidos cancelados como receita |

## Decisão
**Receita = soma de `order_value` (preço + frete) dos pedidos com status diferente de `canceled` e `unavailable`, atribuída ao mês da compra (`purchase_date`).**

## Consequências
- A definição vive num único lugar (`lumen.kpis`) e é reutilizada pelo dashboard e pelo chat.
- Pode ser trocada se o responsável técnico decidir de outra forma. Basta mudar o filtro e o teste correspondente.
