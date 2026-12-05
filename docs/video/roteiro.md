# Roteiro do vídeo de demonstração (LinkedIn, cerca de 87 s)

## Para que serve
- Mostrar em pouco mais de 90 segundos, sem instalar nada, que o Lumen funciona de verdade: dados reais, chat em português e números auditáveis.
- Vai no post do LinkedIn, como destaque, e no README, na seção "Em 30 segundos". Publicado o vídeo, a #64 está fechada.

## Arquivos
| Arquivo | O que é |
|---|---|
| [narracao.json](narracao.json) | Fonte única: falas, telas e o segundo em que cada trecho termina |
| [take_guia.py](take_guia.py) | Grava a tela sem som, nos tempos do JSON. Desenha o cursor e termina no cartão de resultados |
| [montar_video.py](montar_video.py) | Junta o take com a narração (`--tts gemini` padrão com Gemini TTS, ou `--tts edge` com edge-tts) e as legendas em `dist/video/video_guia.mp4` |

Como gerar (app rodando com `LUMEN_LLM_PROVIDER=hybrid uv run streamlit run streamlit_app.py`):
```
uv run --with playwright python docs/video/take_guia.py
uv run python docs/video/montar_video.py --tts gemini
# ou, usando edge-tts como alternativa:
uv run --with edge-tts python docs/video/montar_video.py --tts edge
```

## Sequência e fala
A coluna "Fala" traz o texto do vídeo-guia. Na sua voz, pode falar com suas palavras, mas os números e a ordem continuam os mesmos.

| Tempo | Tela | Fala | Fonte |
|---|---|---|---|
| 0:00–0:11 | Dashboard | "Em muitas empresas, saber quanto se vendeu no mês ou quais entregas atrasaram ainda depende de alguém técnico. O Lumen nasceu para tirar esse intermediário do caminho." | — |
| 0:11–0:28 | Cursor nos cartões e gráficos | "A base são cerca de cem mil pedidos reais, de 2016 a 2018, tratados com DuckDB e dbt. Cada indicador tem uma definição escrita: a receita, por exemplo, soma o valor dos produtos e o frete, e deixa de fora os pedidos cancelados." | README → Dados; [ADR-0010](../adr/0010-definicao-de-receita.md) |
| 0:28–0:34 | Qualidade | "Antes de chegar ao painel, os dados passam por treze verificações automáticas." | [relatório de qualidade](../quality/2026-12-03.md) |
| 0:34–0:44 | Chat: receita de 2017 | "No assistente, a pergunta é feita em português. A IA não faz contas por conta própria: ela consulta os mesmos indicadores do painel." | [ADR-0014](../adr/0014-chat-conversacional.md) |
| 0:44–0:53 | Abre "Ver como calculei" | "Cada resposta mostra como foi calculada. E se a IA citar um número que não veio de uma consulta, a resposta é bloqueada." | [ADR-0007](../adr/0007-seguranca-chat-sql.md), ADR-0014 |
| 0:53–1:00 | Nova conversa: maior ticket médio | "Outro exemplo: o maior ticket médio é o da Paraíba, duzentos e sessenta e quatro reais por pedido." | resposta na tela (R$ 264,64) |
| 1:00–1:14 | Por trás da tela: PRs com CI, ADRs e gates (dados reais, gerados na hora) | "Por trás da interface, o projeto segue a rotina de um time de produto: decisões registradas, cada mudança revisada, integração contínua, tipagem estrita e testes automatizados." | `gh pr list`, [docs/adr](../adr/README.md), gates locais |
| 1:14–1:27 | Cartão final | "A qualidade da IA também é medida: oitenta e dois por cento de acerto num conjunto de testes fixo, contra cinquenta e cinco da primeira versão. O código está no link dos comentários." | [eval conversacional](../../evals/results/2026-12-03-conversational-gemini_gemini-3.5-flash-lite.json) |

## O que precisa ser dito (se cortar, corte o resto)
1. **O problema**, na primeira frase: quem decide depende de alguém técnico.
2. **Dados reais com regra escrita**: cem mil pedidos, e receita definida.
3. **Chat com número auditável**: "Ver como calculei" e a trava contra número inventado. É o diferencial.
4. **Engenharia por trás**: decisões registradas, revisão, CI e testes.
5. **Resultado medido**: 82% contra 55%.
6. **Chamada para ação**: link nos comentários.

## Boas práticas aplicadas
- **Gancho nos 3 primeiros segundos:** começa pelo problema, sem "olá, meu nome é".
- **Cerca de 90 s:** no LinkedIn, vídeo curto retém mais. Um trecho por ideia, sem tela parada sem fala.
- **Legendas embutidas:** o feed começa sem som, e a legenda tem que contar a história sozinha.
- **Cursor visível e movimento suave:** o olho segue o cursor até o ponto de cada fala.
- **Termina num cartão** com os três números, a chamada para ação e o crédito: "Narração gerada por IA (Gemini TTS)". Funciona como miniatura e fecho.
- **Nenhum número sem fonte:** cada número falado está na coluna "Fonte".

## Gravando a sua voz
- Abra o `video_guia.mp4`, ouça uma vez e grave falando junto com a legenda, no mesmo ritmo ou um pouco mais rápido.
- Microfone de fone de ouvido serve. Grave num cômodo pequeno, longe do ventilador, a um palmo da boca.
- Para trocar o áudio sem refazer a tela: `ffmpeg -i video_guia.mp4 -i sua_voz.m4a -map 0:v -map 1:a -c:v copy -shortest final.mp4`.
- Ou edite `narracao.json` com o seu texto e regenere: tela, tempos e legendas acompanham.

## Perguntas da demo (conferidas)
As respostas vêm das gravações em `recordings/llm.json`. Foram conferidas em 2026-12-03 num clone limpo, em modo `hybrid` (PR #89).

| Pergunta | Resposta esperada |
|---|---|
| Qual foi a receita de cada mês em 2017? | Receita mês a mês, com gráfico, e pico em novembro |
| Quais as 5 categorias que mais faturaram? | Beleza e Saúde em 1º (R$ 1.437.665,78) |
| Qual estado tem o maior ticket médio? | Paraíba (PB), R$ 264,64 |
| Quantos pedidos atrasaram em 2018? | 4.079 pedidos (7,73% dos entregues) |
