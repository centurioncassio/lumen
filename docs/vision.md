# Visão do produto — Lumen

## Problema
Na Vertex Store (e-commerce fictício), perguntas simples de negócio ("quanto vendemos em SP no último trimestre?", "qual categoria mais atrasa?") dependem de um analista. Os dados brutos estão espalhados em várias tabelas, sem tratamento e sem garantia de qualidade.

## Usuário
- **Gestor de negócio** (principal): quer números confiáveis rapidamente, sem escrever SQL.
- **Analista** (secundário): quer uma base limpa e modelada para trabalhar.

## Solução
1. **Pipeline de dados**: download → validação → limpeza → modelo analítico em estrela.
2. **Qualidade de dados**: checks automáticos com relatório a cada execução.
3. **Dashboard de KPIs**: receita, ticket médio, atrasos, satisfação e região.
4. **Chat em SQL**: pergunta em português → SQL seguro → resultado → explicação. O SQL fica sempre visível e, se faltar dado, nenhum número é inventado.

## Critérios de sucesso (medidos, nunca estimados)
| Critério | Como medir |
|---|---|
| Chat responde certo | Execution accuracy num eval set versionado |
| Pipeline confiável | Testes com contagens conhecidas e checks de qualidade passando |
| Reprodutível | Roda do zero com um comando, seguindo só o README |

## Fora de escopo
- Autenticação e multiusuário.
- Dados em tempo real ou ingestão incremental.
- Orquestradores (Airflow etc.), cloud paga e infraestrutura de produção.
- Esses pontos entram no README como "Roadmap para produção".

## Marcos
| Marco | Entrega |
|---|---|
| M0 Fundação | Visão, ADRs, AGENTS.md, backlog, CI verde |
| M1 Fatia vertical | Dados → 1 KPI → 1 pergunta no chat → rodando, ponta a ponta |
| M2 Completo | Todos os KPIs, chat robusto, eval com números |
| M3 Vitrine | README final, vídeo, deploy público |
