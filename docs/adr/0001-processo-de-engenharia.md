# ADR-0001 — Processo de engenharia enxuto com GitHub Issues + Projects

- **Status:** Aceito
- **Data:** 2026-12-02
- **Decisor:** Responsável técnico

## Contexto
Projeto de portfólio executado por agentes de IA sob direção de um responsável técnico. Precisa passar profissionalismo e ficar pronto rápido. Processo pesado atrasa a entrega e soa como teatro.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| GitHub Issues + Projects, docs no repo | Processo visível ao recrutador, PR ligado a issue, padrão de mercado | Depende do GitHub |
| Backlog só em Markdown | Simples, offline | Menos visível, sem vínculo com PRs |

## Decisão
- Trabalho, bugs e pendências: **GitHub Issues + Projects**, organizados por Milestones (M0 a M3).
- Decisões: **ADRs** em `docs/adr/`. Regras para agentes: `AGENTS.md`.
- **Fatia vertical primeiro**: o M1 entrega um ponta a ponta mínimo, e os marcos seguintes ampliam.
- Regra de corte: um artefato só existe se guia um agente ou é visto por quem avalia o projeto.

## Por quê
- Processo real e rastreável, sem burocracia que não agrega.
- Fatia vertical mantém o projeto apresentável desde cedo e expõe riscos de integração logo.

## Consequências
- Sem sprints, estimativas ou PRD longo.
- Decisões de arquitetura sempre passam pelo responsável técnico (AGENTS.md §4).
