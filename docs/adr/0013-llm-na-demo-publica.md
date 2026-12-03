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
