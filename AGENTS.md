# AGENTS.md — Regras de engenharia do Lumen

Vale para todo agente de IA que trabalhar neste repositório. Ler inteiro antes de qualquer ação.

## 1. Fontes de verdade
| O quê | Onde |
|---|---|
| Problema, escopo, marcos | [docs/vision.md](docs/vision.md) |
| Decisões de arquitetura | [docs/adr/](docs/adr/README.md) |
| O que fazer agora | GitHub Issues + Projects (milestone ativo) |
| Mapa do projeto (visão macro para o humano) | [docs/map/](docs/map/index.html): abrir `index.html` no navegador ([ADR-0015](docs/adr/0015-mapa-do-projeto.md)) |

Se algo não estiver decidido num ADR aceito, **não decida**: abra uma *decision request* (§4).

## 2. Papéis
| Papel | Responsabilidade |
|---|---|
| Responsável técnico (humano) | Decide arquitetura, escopo e prioridade; acionado só nos gatilhos de exceção ([ADR-0012](docs/adr/0012-merge-autonomo-com-revisor.md)) |
| Arquiteto (agente) | Prepara decision requests, escreve ADRs e quebra o backlog em issues |
| Implementador (agente) | Executa **uma issue por vez**, dentro do critério de aceite |
| Revisor (agente) | **Obrigatório** em PR de código. É outro agente (não o implementador), rodando Opus. Revisa o PR contra a issue, este arquivo, os ADRs **e a integração com a `main`** (contratos, paths, formatos) |

## 3. Fluxo de trabalho
1. Pegue só issue com critério de aceite e dependências resolvidas.
2. Implemente só o escopo da issue: sem refactor, extra ou "já que estou aqui".
3. Verifique: os gates automáticos passam **e** o critério de aceite foi demonstrado (comando, saída, número).
4. Branch `<nº-issue>-<slug>`, commits Conventional Commits, PR com template preenchido. **Nunca commit direto na `main`.** O agente faz o merge squash, sem pedir aprovação, quando **todas** valem ([ADR-0012](docs/adr/0012-merge-autonomo-com-revisor.md)): CI verde; revisor independente aprovou; critério de aceite demonstrado com evidência medida e mutações aplicadas; nenhum gatilho de exceção. **Gatilhos** (pare e abra um decision request, §4): decisão fora de ADR que muda contrato público, comportamento visível ou formato de dado; critério não demonstrado, mutação não aplicada, ou teste desativado/afrouxado; revisor reprovou e a correção não é óbvia; prova em ambiente real ou ação irreversível fora do repo; mudança de escopo, milestone ou ADR. Decisões menores ficam registradas no PR. Ao fechar o milestone, rode `uv run python docs/map/sync_milestones.py` (atualiza os marcos salvos no mapa) e entregue **um** resumo (PRs mergeados, decisões menores, issues abertas). PR só de ADR já decidido: merge com CI verde.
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
- [ ] Mapa atualizado (`docs/map/map.js`) quando um componente nasce, muda ou troca de status; texto curto e em linguagem simples.
- [ ] Sem TODO solto: pendência vira issue.

## 7. Padrões de código
Conforme o [ADR-0003](docs/adr/0003-stack-base.md):
- **Python 3.13+ via `uv`.** Dependência só com `uv add`; o `uv.lock` é versionado. Todo comando via `uv run`.
- **Layout:** código em `src/lumen/`, testes em `tests/`, espelhando a estrutura do código.
- **Gates (local e CI):** `uv run ruff check`, `uv run ruff format --check`, `uv run mypy --strict src tests streamlit_app.py`, `uv run pytest`, `uv run python docs/map/check_map.py`. PR só com todos verdes.
- **Tipos:** toda função tem type hints completos; `Any` só com justificativa no código.
- **Idioma:** nomes, docstrings e comentários em inglês; docs, issues, PRs e commits em pt-BR.
- **Proibido** desativar regra de lint ou de tipo (`# noqa`, `# type: ignore`) sem justificativa na mesma linha.

## 8. Escrita de instruções para agentes (inspirado no ASD-STE100)

Vale para AGENTS.md, issues, tasks, descrições de PR e critérios de saída. Não vale para ADRs e visão, que precisam de argumentação.

1. Uma instrução por frase.
2. Imperativo e voz ativa ("Crie o branch", não "O branch deve ser criado").
3. Frase curta: ≤20 palavras em passo, ≤25 em descrição.
4. Um termo por conceito, sem sinônimo no mesmo documento.
5. Números e caminhos exatos; sem "alguns", "perto de", "uns" (`src/x.cs:42`, `≤ 3 ms`).
6. Condição antes da ação ("Se o teste falhar, pare.").
7. Passos em lista numerada, na ordem de execução.
8. Critério de saída é checagem sim/não; sem "bom", "adequado", "limpo".
