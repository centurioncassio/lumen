# ADR-0002 — Fluxo Git: um PR por issue

- **Status:** Aceito (regra de merge substituída por [ADR-0012](0012-merge-autonomo-com-revisor.md))
- **Data:** 2026-12-02
- **Decisor:** Responsável técnico
- **Issue:** #1

## Contexto
O código é escrito por agentes de IA. É preciso uma porta de verificação antes de qualquer mudança chegar à `main`.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| PR por issue | Gate de CI e revisão, histórico rastreável, padrão de mercado | Mais passos (executados pelos agentes) |
| Commit direto na main | Simples | Sem gate: um erro do agente chega direto à main |

## Decisão
- Toda mudança nasce de uma issue e entra na `main` **só via PR**.
- Branch: `<nº-issue>-<slug-curto>` (ex.: `9-ci-esqueleto`), criada a partir da `main` atualizada.
- Commits: [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
- PR: template preenchido, `Closes #N`, CI verde e aprovação do responsável técnico.
- Merge: **squash** (1 commit por issue na `main`). A branch é apagada após o merge.

## Por quê
- O erro do agente para no PR, e a `main` fica sempre funcional.
- Cada mudança fica ligada ao seu porquê (issue) e à sua prova (CI e evidência).

## Consequências
- Este repo autoriza explicitamente a criação de uma branch por issue pelos agentes.
- Nenhum commit direto na `main` após este ADR.
- Adendo (2026-12-02, decisão do responsável técnico): um PR que só registra um ADR já decidido pode ser mergeado pelo agente sem nova aprovação. PRs de código continuam exigindo aprovação.
