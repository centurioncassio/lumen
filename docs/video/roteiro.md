# Roteiro do vídeo de demonstração (LinkedIn, cerca de 90 s)

## Para que serve
- Mostrar em 90 segundos, sem instalar nada, que o Lumen funciona de verdade: dados reais, chat em português e números auditáveis.
- Vai no post do LinkedIn, como destaque, e no README, na seção "Em 30 segundos". Publicado o vídeo, a #64 está fechada.

## Arquivos
| Arquivo | O que é |
|---|---|
| [narracao.json](narracao.json) | Fonte única: falas, telas e o segundo em que cada trecho termina |
| [take_guia.py](take_guia.py) | Grava a tela sem som, nos tempos do JSON. Desenha o cursor e termina no cartão de resultados |
| [montar_rascunho.py](montar_rascunho.py) | Junta o take com a voz sintética do Windows e as legendas em `dist/video/rascunho.mp4`. Serve só de guia de ritmo |

Como gerar (app rodando com `LUMEN_LLM_PROVIDER=hybrid uv run streamlit run streamlit_app.py`):
```
uv run --with playwright python docs/video/take_guia.py
uv run python docs/video/montar_rascunho.py
```

## Sequência e fala
A coluna "Fala" traz o texto do rascunho. Na sua voz, pode falar com suas palavras, mas os números e a ordem continuam os mesmos.

| Tempo | Tela | Fala | Fonte |
|---|---|---|---|
| 0:00–0:11 | Dashboard | "Numa loja online, quem decide depende de alguém técnico para saber quanto vendeu e o que atrasou. O Lumen acaba com essa espera." | — |
| 0:11–0:29 | Cursor nos cartões e gráficos | "São cerca de cem mil pedidos reais, de 2016 a 2018, tratados com DuckDB e dbt. Cada indicador tem definição escrita: receita é itens mais frete, sem cancelados." | README → Dados; [ADR-0010](../adr/0010-definicao-de-receita.md) |
| 0:29–0:37 | Qualidade | "A cada execução, treze checks validam os dados. Hoje, zero falhas." | [relatório de qualidade](../quality/2026-12-03.md) |
| 0:37–0:51 | Chat: receita de 2017 | "Agora, o assistente. O gestor pergunta em português, e a IA busca os números nas mesmas regras do dashboard, sem cálculo improvisado." | [ADR-0014](../adr/0014-chat-conversacional.md) |
| 0:51–1:01 | Abre "Ver como calculei" | "Todo número é auditável. Se a IA citar um número que não veio de uma consulta, a resposta é bloqueada." | [ADR-0007](../adr/0007-seguranca-chat-sql.md), ADR-0014 |
| 1:01–1:10 | Nova conversa: maior ticket médio | "Mais uma: o maior ticket médio é da Paraíba, duzentos e sessenta e quatro reais." | resposta na tela (R$ 264,64) |
| 1:10–1:29 | Cartão final | "A qualidade da IA é medida num eval versionado: oitenta e dois por cento de acerto, contra cinquenta e cinco da primeira versão. Cada decisão tem ADR, cada mudança passa por CI e revisão. Link nos comentários." | [eval conversacional](../../evals/results/2026-12-03-conversational-gemini_gemini-3.5-flash-lite.json) |

## O que precisa ser dito (se cortar, corte o resto)
1. **O problema**, na primeira frase: quem decide depende de alguém técnico.
2. **Dados reais com regra escrita**: cem mil pedidos, e receita definida.
3. **Chat com número auditável**: "Ver como calculei" e a trava contra número inventado. É o diferencial.
4. **Resultado medido**: 82% contra 55%.
5. **Chamada para ação**: link nos comentários.

## Boas práticas aplicadas
- **Gancho nos 3 primeiros segundos:** começa pelo problema, sem "olá, meu nome é".
- **90 s:** no LinkedIn, vídeo curto retém mais. Um trecho por ideia, sem tela parada sem fala.
- **Legendas embutidas:** o feed começa sem som, e a legenda tem que contar a história sozinha.
- **Cursor visível e movimento suave:** o olho segue o cursor até o ponto de cada fala.
- **Termina num cartão** com os três números e a chamada para ação, que funciona como miniatura e fecho.
- **Nenhum número sem fonte:** cada número falado está na coluna "Fonte".

## Gravando a sua voz
- Abra o `rascunho.mp4`, ouça uma vez e grave falando junto com a legenda, no mesmo ritmo ou um pouco mais rápido.
- Microfone de fone de ouvido serve. Grave num cômodo pequeno, longe do ventilador, a um palmo da boca.
- Para trocar o áudio sem refazer a tela: `ffmpeg -i rascunho.mp4 -i sua_voz.m4a -map 0:v -map 1:a -c:v copy -shortest final.mp4`.
- Ou edite `narracao.json` com o seu texto e regenere: tela, tempos e legendas acompanham.

## Perguntas da demo (conferidas)
As respostas vêm das gravações em `recordings/llm.json`. Foram conferidas em 2026-12-03 num clone limpo, em modo `hybrid` (PR #89).

| Pergunta | Resposta esperada |
|---|---|
| Qual foi a receita de cada mês em 2017? | Receita mês a mês, com gráfico, e pico em novembro |
| Quais as 5 categorias que mais faturaram? | Beleza e Saúde em 1º (R$ 1.437.665,78) |
| Qual estado tem o maior ticket médio? | Paraíba (PB), R$ 264,64 |
| Quantos pedidos atrasaram em 2018? | 4.079 pedidos (7,73% dos entregues) |
