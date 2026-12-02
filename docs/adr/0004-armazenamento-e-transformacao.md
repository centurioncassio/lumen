# ADR-0004 — Armazenamento em DuckDB e transformação com dbt

- **Status:** Aceito
- **Data:** 2026-12-02
- **Decisor:** Responsável técnico
- **Issue:** #3

## Contexto
Os dados brutos da Olist (CSV) precisam virar um modelo analítico confiável (raw → staging → marts, em estrela), com testes de qualidade e documentação.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| DuckDB + dbt (`dbt-duckdb`) | Padrão de mercado; ordem de execução, testes de dados, documentação e linhagem prontos | Mais uma ferramenta |
| DuckDB + SQL puro via Python | Menos peças | Reimplementa ordem, testes e documentação à mão |

## Decisão
- **Armazenamento:** DuckDB, banco analítico em arquivo único, sem servidor.
- **Transformação:** dbt com o adaptador `dbt-duckdb`. As camadas `staging` e `marts` ficam como modelos SQL versionados.
- **Qualidade de dados:** testes do dbt (`not_null`, `unique`, `relationships`, intervalos), complementados por pytest onde o dbt não alcançar.

## Por quê
- Evita construir infraestrutura que o dbt já entrega.
- É uma competência reconhecida em vagas de dados.

## Consequências
- A ingestão (download, checksum, carga raw) fica em Python e a transformação fica em dbt.
- O CI precisa rodar `dbt build` (modelos + testes) sobre uma amostra dos dados.
