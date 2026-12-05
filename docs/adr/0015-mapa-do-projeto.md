# ADR-0015 — Mapa visual do projeto

- **Status:** Aceito
- **Data:** 2026-12-05
- **Decisor:** Responsável técnico
- **Issue:** #127

## Contexto
Os agentes executam com autonomia (ADR-0012). O responsável técnico precisa de uma visão macro, clara e rápida do projeto (camadas, componentes, status, como e por que) para questionar, pedir ajustes e aprender, sem aprovar cada passo.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| Mapa HTML próprio, dados num arquivo versionado | Abre sem instalar nada; fluxos guiados e docs resumidas; diff legível no PR | Precisa ser mantido em todo PR |
| Diagramas Mermaid no README | Renderiza no GitHub | Estático; sem status, sem clique, sem fluxo guiado |
| Structurizr / Backstage | Ferramentas de mercado (C4, catálogo) | Infra e curva de aprendizado desproporcionais ao projeto |

## Decisão
- `docs/map/index.html` desenha `docs/map/map.js`, que é a fonte única: fases, camadas, componentes (o que faz, por que, como, status, ADRs, issues, arquivos), fluxos guiados e resumo das docs.
- O mapa é atualizado em todo PR que cria, muda ou troca o status de um componente (Definition of Done).
- `docs/map/check_map.py` roda no CI e falha se o mapa citar algo inexistente ou deixar código sem cobertura.

## Por quê
- Supervisão pelo que se vê, não por aprovação a cada passo.
- O check no CI impede que o mapa fique desatualizado sem ninguém perceber.

## Consequências
- Mais um item no PR, de baixo custo: editar o JSON do componente.
- Texto do mapa sempre curto e em linguagem simples; o detalhe fica nos ADRs e no código.
