# ADR-0008 — Ciência de dados: impacto do atraso na nota de review

- **Status:** Aceito
- **Data:** 2026-12-02
- **Decisor:** Responsável técnico
- **Issue:** #7

## Contexto
Uma análise de ciência de dados agrega valor para vagas de dados, mas precisa caber no prazo e ser defensável com os dados disponíveis.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| Previsão de demanda por categoria | Chamativa | Série curta (2016–2018), previsão difícil de defender |
| **Atraso → nota baixa** | Usa o modelo já construído, pergunta de negócio clara, cabe no prazo | Escopo menos "vistoso" |
| Segmentação RFM | Conhecida no varejo | A maioria dos clientes da Olist compra uma vez só, e a segmentação perde força |
| Nenhuma | Economiza tempo | Perde um diferencial para vagas de dados |

## Decisão
Analisar a relação entre o atraso na entrega (real vs. prometida) e a nota de review, no M2.

## Por quê
- Responde a uma pergunta que o gestor faria: quanto o atraso custa em satisfação.
- Reaproveita os marts de entrega e de review, sem pipeline paralelo.

## Consequências
- Método, métricas e limitações (correlação ≠ causalidade) ficam definidos na issue de implementação do M2.
- O resultado aparece no dashboard e no README, com premissas explícitas.
