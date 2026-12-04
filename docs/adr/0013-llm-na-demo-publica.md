# ADR-0013 — LLM na demo pública: híbrido (offline + chave com limite por sessão)

- **Status:** Aceito
- **Data:** 2026-12-03
- **Decisor:** Responsável técnico
- **Issue:** #58
- **Completa:** [ADR-0009](0009-deploy.md) (escolha deixada para o M3)

## Contexto
A demo pública não pode depender da cota gratuita do Gemini nem deixar a chave exposta a abuso. Ainda assim, ela precisa mostrar o chat de verdade.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| A) Só offline | Custo e risco zero | Só responde as perguntas gravadas |
| B) Chave com limite por visitante | Responde qualquer pergunta | A cota pode acabar e as perguntas de exemplo podem falhar |
| C) Híbrido | Os exemplos sempre funcionam e as perguntas livres mostram o chat real | Exige limite por sessão e secrets no deploy |

## Decisão
**C.** Primeiro, a pergunta é respondida pelas gravações (modo offline, ADR-0006). Sem resposta gravada, ela vai ao provedor real, até um limite de perguntas livres por sessão, definido por configuração. Passado o limite, ou se a IA estiver indisponível, o chat diz isso com clareza e sugere as perguntas de exemplo.

## Por quê
- As perguntas de exemplo, que são o roteiro do vídeo, nunca dependem da API.
- O limite por sessão protege a cota sem esconder o chat real.

## Consequências
- Implementação: #65.
- O deploy (#61) precisa dos secrets `GEMINI_API_KEY` e `GEMINI_MODEL`.

## Adendo (2026-12-04): teto global diário
Decisão do responsável técnico em 2026-12-04, implementada na #115.
- O limite por sessão vivia só no estado da sessão: recarregar a página ou abrir outra aba o zerava, e cada pergunta livre faz até 7 chamadas ao Gemini.
- Mantém-se o limite por sessão e soma-se um **teto diário por processo** (dia em UTC), compartilhado por todas as sessões: `LUMEN_DEMO_DAILY_FREE_QUESTIONS`, padrão 100 (premissa, não medição).
- Esgotado o teto, o chat recusa sem chamar o provedor e sugere as perguntas de exemplo. Perguntas respondidas pelas gravações não consomem o teto.
- Cada pergunta digitada fica limitada a 500 caracteres.
- O contador vive em memória: reiniciar o processo o zera.
