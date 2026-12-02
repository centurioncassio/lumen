# AGENTS.md — Regras de engenharia do Lumen

Vale para todo agente de IA que trabalhar neste repositório. Ler inteiro antes de qualquer ação.

## 1. Fontes de verdade
| O quê | Onde |
|---|---|
| Problema, escopo, marcos | [docs/vision.md](docs/vision.md) |
| Decisões de arquitetura | [docs/adr/](docs/adr/README.md) |
| O que fazer agora | GitHub Issues + Projects (milestone ativo) |

Se algo não estiver decidido num ADR aceito, **não decida**: abra uma *decision request* (§4).

## 2. Papéis
| Papel | Responsabilidade |
|---|---|
| Responsável técnico (humano) | Decide arquitetura, escopo e prioridade, e aprova os merges |
| Arquiteto (agente) | Prepara decision requests, escreve ADRs e quebra o backlog em issues |
| Implementador (agente) | Executa **uma issue por vez**, dentro do critério de aceite |
| Revisor (agente) | Revisa o PR contra a issue, este arquivo e os ADRs |

## 3. Fluxo de trabalho
1. Pegue só issue com critério de aceite e dependências resolvidas.
2. Implemente só o escopo da issue: sem refactor, extra ou "já que estou aqui".
3. Verifique: os gates automáticos passam **e** o critério de aceite foi demonstrado (comando, saída, número).
4. Branch `<nº-issue>-<slug>`, commits Conventional Commits, PR com template preenchido. Merge squash só com CI verde e aprovação do responsável técnico ([ADR-0002](docs/adr/0002-fluxo-git.md)). **Nunca commit direto na `main`.** Exceção ao aprovador: um PR que só registra um ADR já decidido pelo responsável técnico pode ser mergeado pelo agente.
5. Achou bug ou pendência fora do escopo? Abra uma issue nova. Não corrija junto.

## 4. Protocolo de decisão
Toda decisão de arquitetura, stack, contrato ou escopo vai para o responsável técnico **antes** de ser implementada, como issue `type:decision`, neste formato:

```
Contexto: o problema, em até 3 linhas, sem jargão ou com o jargão explicado.
Opções: A / B (/ C), cada uma com 1 linha de prós e contras.
Recomendação: a opção e o porquê, em 1 linha.
Impacto: o que muda no projeto, conforme a escolha.
```
Decidido: vira um ADR em `docs/adr/` e a issue é fechada com o link.

## 5. Regras inegociáveis
- **Nenhum número inventado.** Métrica só se medida; premissa sempre explícita.
- **Causa raiz, não remendo.** Proibido hardcode de resultado esperado, teste afrouxado ou guarda que esconde bug.
- **Segredos só em `.env`** (nunca versionado). Manter `.env.example` atualizado.
- **Dados brutos fora do git.** Download por script, com checksum.
- **Escopo menor e completo > grande e pela metade.**

## 6. Definition of Done (toda issue)
- [ ] Critério de aceite demonstrado, com a evidência no PR.
- [ ] Testes cobrindo o comportamento novo.
- [ ] Gates de CI verdes.
- [ ] Docs atualizadas, quando o comportamento ou o uso mudou.
- [ ] Sem TODO solto: pendência vira issue.

## 7. Padrões de código
Conforme o [ADR-0003](docs/adr/0003-stack-base.md):
- **Python 3.13+ via `uv`.** Dependência só com `uv add`; o `uv.lock` é versionado. Todo comando via `uv run`.
- **Layout:** código em `src/lumen/`, testes em `tests/`, espelhando a estrutura do código.
- **Gates (local e CI):** `uv run ruff check`, `uv run ruff format --check`, `uv run mypy --strict src tests streamlit_app.py`, `uv run pytest`. PR só com todos verdes.
- **Tipos:** toda função tem type hints completos; `Any` só com justificativa no código.
- **Idioma:** nomes, docstrings e comentários em inglês; docs, issues, PRs e commits em pt-BR.
- **Proibido** desativar regra de lint ou de tipo (`# noqa`, `# type: ignore`) sem justificativa na mesma linha.
