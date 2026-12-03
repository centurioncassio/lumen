# ADR-0007 — Segurança do chat em SQL

- **Status:** Aceito (regra "SQL sempre visível" alterada pelo [ADR-0014](0014-chat-conversacional.md))
- **Data:** 2026-12-02
- **Decisor:** Responsável técnico
- **Issue:** #6

## Contexto
O LLM gera SQL a partir de texto livre. O sistema não pode alterar dados, travar nem apresentar um número que não veio do banco.

## Decisão
Defesa em camadas. Cada trava é independente e testada:

| Trava | Protege contra |
|---|---|
| Conexão DuckDB **read-only** | Escrita ou alteração de dados |
| Validação com `sqlglot`: só um único `SELECT` (sem DDL/DML, sem múltiplos comandos) | Comando perigoso antes da execução |
| Limite de linhas no resultado | Resposta gigante |
| Timeout por consulta | Consulta pesada travando o sistema |
| Falha → 1 autocorreção com a mensagem de erro → "não consegui responder" | Número inventado |

Regras de produto:
- O SQL executado fica sempre visível ao usuário.
- Pergunta ambígua: pedir esclarecimento ou declarar a premissa usada.
- Ao LLM vão só o esquema, a descrição das colunas, exemplos e, no máximo, uma amostra pequena. Nunca a base inteira.

## Adendo de implementação (2026-12-03, #25)
- A conexão também desliga o acesso a arquivos e rede a partir do SQL (`enable_external_access=false`) e trava a configuração (`lock_configuration=true`). Sem isso, um `SELECT` válido poderia ler arquivos locais com `read_csv`.
- O validador aceita só tabelas `marts.*` (ou CTEs), rejeita funções de tabela e funções `read_*`, `glob` e `getenv`.
- O timeout interrompe só o cursor da consulta, sem afetar as outras sessões.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| Defesa em camadas | Uma falha isolada não compromete o sistema | Mais testes |
| Confiar no prompt ("gere só SELECT") | Simples | O LLM não é garantia, e uma injeção de prompt contorna |

## Consequências
- Cada trava tem teste automatizado com um caso malicioso.
- A taxa de "não consegui" entra no eval (M2) junto com a acurácia.
