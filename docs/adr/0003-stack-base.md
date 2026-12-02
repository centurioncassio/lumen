# ADR-0003 — Stack base, tooling e idioma

- **Status:** Aceito
- **Data:** 2026-12-02
- **Decisor:** Responsável técnico
- **Issue:** #2

## Contexto
Todo o código precisa seguir as mesmas ferramentas e padrões, com verificação automática, para que agentes diferentes produzam código consistente.

## Decisão
| Peça | Escolha | Papel |
|---|---|---|
| Linguagem | Python 3.13+ | Ecossistema de dados e IA (DuckDB, Streamlit, SDKs de LLM) |
| Ambiente e dependências | `uv` (+ `uv.lock` versionado) | Ambiente isolado e reprodutível |
| Lint e formatação | `ruff` | Estilo único e erros comuns |
| Tipos | `mypy --strict` | Erros de tipo detectados antes da execução |
| Testes | `pytest` | Testes automáticos |
| Hooks locais | `pre-commit` | Roda ruff e mypy antes de cada commit |
| Idioma | Código (nomes, docstrings, comentários) em inglês; docs, ADRs, issues, PRs e commits em pt-BR | Norma de mercado e público-alvo no Brasil |

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| Stack acima | Padrão moderno de mercado, rápida, já instalada | — |
| Docs também em inglês | Alcance internacional | Menos acessível para as vagas-alvo no Brasil (README em inglês pode vir no M3) |

## Adendo (2026-12-02)
Versão mínima elevada de 3.12 para **3.13** (decisão do responsável técnico, issue #20): o Python 3.12 baixado pelo `uv` estava bloqueado pelo firewall local, e o 3.13 já instalado atende ao ADR. O CI segue o `.python-version`.

## Consequências
- Padrões de código detalhados no AGENTS.md §7.
- O CI (#9) roda exatamente os mesmos gates do pre-commit, mais o pytest.
