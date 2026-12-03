# ADR-0014 — Chat conversacional com ferramentas de KPI e SQL recolhida

- **Status:** Aceito
- **Data:** 2026-12-03
- **Decisor:** Responsável técnico
- **Issue:** #69, #70, #71
- **Altera:** [ADR-0007](0007-seguranca-chat-sql.md) (a regra "SQL sempre visível")

## Contexto
No teste do responsável técnico, o chat respondeu de forma seca: SQL primeiro e tabela crua. Para a pergunta "situação da empresa", o modelo juntou pedidos com itens e somou cada pedido uma vez por item. A receita saiu R$ 20.152.630,23, quando o certo é R$ 15.735.527,03. As travas atuais verificam se a SQL é segura, não se o cálculo está certo.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| A) Conversacional, com ferramentas de KPI e SQL livre como reserva | Números validados nas perguntas amplas; conversa natural | Contrato do LLM ganha tool calling; 3 issues |
| B) Só deixar a resposta atual mais amigável | Rápido | O erro de soma continua possível |
| C) Adiar para depois do M3 | Nenhum custo agora | A demo e o vídeo mostram o chat seco e com risco de número errado |

## Decisão
**A.**
- A IA conversa em português simples e mantém o histórico da sessão.
- Para responder, ela chama **ferramentas** que devolvem números de `lumen.kpis` (as mesmas regras dos ADR-0010 e ADR-0011). A SQL gerada (`consultar_sql`) fica como reserva para perguntas que nenhuma ferramenta cobre, com todas as travas do ADR-0007.
- A regra "SQL sempre visível" do ADR-0007 vira **"cálculo sempre auditável"**: a resposta mostra texto primeiro, e a SQL e as ferramentas usadas ficam num "Ver como calculei" recolhido. Código aparece só quando o usuário pede.
- A regra de nunca inventar número continua valendo: todo número vem de uma ferramenta ou de uma consulta executada.

## Por quê
- Perguntas amplas são as mais comuns para um gestor e as mais propensas a erro de SQL. As ferramentas usam regras já testadas.
- Facilidade de uso é requisito de produto para o usuário principal (gestor de negócio, ver a visão).

## Consequências
- O `LLMProvider` ganha tool calling, e os provedores falso, offline e de cache acompanham.
- O eval passa a medir também as respostas em texto (#71).
