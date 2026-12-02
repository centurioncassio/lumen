# ADR-0006 — Integração com LLM: provedor gratuito, abstração e modo offline

- **Status:** Aceito
- **Data:** 2026-12-02
- **Decisor:** Responsável técnico
- **Issue:** #5

## Contexto
O chat precisa de um LLM com custo zero. Planos gratuitos têm limite de uso, e a demo e o vídeo não podem depender da disponibilidade da API.

## Decisão
1. **Provedor:** Gemini (plano gratuito) como principal e Groq (plano gratuito) como reserva. Os limites vigentes são verificados e documentados na implementação.
2. **Abstração:** interface `LLMProvider`; o provedor é escolhido por configuração. Os testes usam um provedor falso determinístico.
3. **Modo demo offline:** respostas reais gravadas e reproduzidas, ativado por configuração.
4. **Robustez:** retry com backoff em limite de taxa (HTTP 429) e cache de respostas.
5. **Segredos:** chaves só em `.env`, com `.env.example` versionado.
6. **Prompts** versionados em arquivo.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| Provedor gratuito + abstração + offline | Custo zero, demo à prova de falha, testável | Mais uma camada de código |
| Chamar o SDK de um provedor direto | Menos código | Preso ao provedor, testes custam API, demo frágil |
| Modelo local | Sem limite de API | Hardware disponível insuficiente |

## Consequências
- O núcleo do chat não conhece nenhum provedor específico.
- O eval (M2) pode rodar por provedor, gerando uma tabela comparativa.
