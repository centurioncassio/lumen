# Roteiro do vídeo de demonstração (LinkedIn, cerca de 2 min 30 s)

- **Onde gravar:** a demo pública ([#61](../../../../issues/61)) ou o app local em modo `hybrid`. Nos dois casos, as perguntas de exemplo vêm das gravações e não dependem da cota da IA.
- **Tela:** 1280×720 ou maior, tema escuro, zoom do navegador em 100%.
- **Regra:** cada número falado tem fonte versionada, indicada na coluna "Fonte". Não fale número que não está na tela ou nesta tabela.
- **Take guia:** com o app rodando (`LUMEN_LLM_PROVIDER=hybrid uv run streamlit run streamlit_app.py`), rode uma vez `uv run --with playwright playwright install ffmpeg` e depois `uv run --with playwright python docs/video/take_guia.py`. Ele grava em `dist/video/` a sequência de tela sem áudio, com estas mesmas pausas, de 0:00 a 2:05. O trecho do README e do GitHub você grava à mão (o repositório é privado).

## Sequência
| Tempo | Tela | Ação | Fala (sugestão) | Fonte |
|---|---|---|---|---|
| 0:00–0:15 | Dashboard | Parado | "Numa loja online, quem decide depende de alguém técnico para saber quanto vendeu, o que atrasou e por quê. Eu construí o Lumen para resolver isso." | — |
| 0:15–0:45 | Dashboard | Passar o mouse nos cartões e nos gráficos | "São cerca de 100 mil pedidos reais da Olist, de 2016 a 2018. Os dados passam por um pipeline com checksum, DuckDB e dbt, e cada KPI tem uma definição escrita. Receita, por exemplo, é itens mais frete, sem cancelados." | README → Dados; [ADR-0010](../adr/0010-definicao-de-receita.md) |
| 0:45–1:00 | Qualidade | Abrir a página | "A cada execução, 13 checks de qualidade rodam sobre os marts: hoje, zero falhas, e as particularidades da fonte ficam documentadas." | [relatório de qualidade](../quality/2026-12-03.md) |
| 1:00–1:35 | Chat | Clicar em "Qual foi a receita de cada mês em 2017?" e esperar a resposta | "E aqui está o assistente. O gestor pergunta em português e a IA busca os números nas mesmas regras do dashboard, não num cálculo improvisado." | [ADR-0014](../adr/0014-chat-conversacional.md) |
| 1:35–1:50 | Chat | Abrir "Ver como calculei" | "Todo número é auditável: aqui está exatamente o que foi consultado. Se a IA citar um número que não veio de uma consulta, uma trava bloqueia a resposta." | [ADR-0007](../adr/0007-seguranca-chat-sql.md), ADR-0014 |
| 1:50–2:05 | Chat | "Nova conversa" → clicar em "Qual estado tem o maior ticket médio?" | "Mais uma: o maior ticket médio é da Paraíba, R$ 264,64." | resposta na tela |
| 2:05–2:25 | README (seção "Resultados medidos") | Rolar até a tabela | "Medi a qualidade da IA num eval versionado: 82% de respostas certas, contra 55% da primeira versão, que só gerava SQL." | [eval conversacional](../../evals/results/2026-12-03-conversational-gemini_gemini-3.5-flash-lite.json) |
| 2:25–2:40 | README ou GitHub (ADRs, CI) | Mostrar o índice de ADRs e o selo do CI | "Cada decisão tem um ADR, cada mudança passa por CI e revisão. O código está no GitHub. Link nos comentários." | [ADRs](../adr/README.md) |

## Perguntas da demo (conferidas)
As respostas abaixo vêm das gravações em `recordings/llm.json`. Foram conferidas em 2026-12-03 num clone limpo, em modo `hybrid` (PR #89).

| Pergunta | Resposta esperada |
|---|---|
| Qual foi a receita de cada mês em 2017? | Receita mês a mês, com gráfico, e pico em novembro |
| Quais as 5 categorias que mais faturaram? | Beleza e Saúde em 1º (R$ 1.437.665,78) |
| Qual estado tem o maior ticket médio? | Paraíba (PB), R$ 264,64 |
| Quantos pedidos atrasaram em 2018? | 4.079 pedidos (7,73% dos entregues) |

## Depois de gravar
- Publique o vídeo e ponha o link no README, na seção "Em 30 segundos". Isso fecha a #64.
