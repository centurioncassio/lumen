# ADR-0012 — Merge autônomo com revisor independente e gatilhos de exceção

- **Status:** Aceito
- **Data:** 2026-12-03
- **Decisor:** Responsável técnico
- **Issue:** #55
- **Substitui:** a regra de merge do [ADR-0002](0002-fluxo-git.md)

## Contexto
Pedir aprovação humana a cada PR faz o humano aprovar sem ler. A garantia passa a vir de verificação objetiva, e o humano só é acionado quando a decisão é dele.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| Aprovação humana em todo PR | Controle nominal | Aprovação sem leitura; humano vira gargalo |
| Merge pelo agente com verificação objetiva e gatilhos de exceção | Verificação real; humano acionado só quando importa | Exige revisor independente e evidência disciplinada |

## Decisão
O agente faz o **squash merge sem pedir aprovação** quando **todas** as condições valem:
1. O CI está verde.
2. Um **revisor independente** aprovou o PR: outro agente, que não implementou o PR, rodando Opus. Ele confere o PR contra a issue, o AGENTS.md e os ADRs, **e contra a integração com a `main`**: contratos, paths e formatos que outras peças usam.
3. O critério de aceite está demonstrado com evidência medida, e as mutações foram de fato aplicadas.
4. Nenhum gatilho de exceção disparou.

**Gatilhos de exceção.** Nestes casos, pare o merge e leve ao humano como decision request (Contexto / Opções / Recomendação / Impacto):
- decisão fora de ADR que muda contrato público, comportamento visível ao usuário ou formato de dado;
- critério de aceite não demonstrado, mutação não aplicada, ou teste desativado ou afrouxado;
- o revisor reprovou e a correção não é óbvia;
- prova em ambiente real ou ação irreversível fora do repositório;
- mudança de escopo, de milestone ou de ADR.

Decisões menores (internas e reversíveis) ficam registradas no PR. Ao fechar o milestone, o agente entrega ao humano **um** resumo com os PRs mergeados, as decisões menores e as issues abertas.

PR que só registra um ADR já decidido pode ser mergeado com CI verde, sem revisor.

## Por quê
- Uma aprovação sem leitura não verifica nada. O revisor independente e a evidência medida verificam de fato.
- Os defeitos entre PRs (contratos, paths, formatos) são os que o CI não pega, por isso a revisão de integração é obrigatória.
- A atenção humana fica reservada para o que só o humano pode decidir.

## Consequências
- Menos interrupções: o humano recebe decision requests e um resumo por milestone.
- Cada PR de código custa uma revisão adicional, feita por agente.
- O resto do ADR-0002 (PR por issue, branch, Conventional Commits, squash) continua valendo.
