# Lumen — Plataforma de Dados + BI com Chat em SQL

> Respostas sobre vendas, frete e satisfação em segundos, sem depender de alguém técnico.

[![CI](https://github.com/centurioncassio/lumen/actions/workflows/ci.yml/badge.svg)](https://github.com/centurioncassio/lumen/actions/workflows/ci.yml)

**Status:** 🚧 M1 — Fatia vertical. Acompanhe em [Issues](../../issues) e [Milestones](../../milestones).

## Problema
O gestor da Vertex Store (e-commerce fictício) depende de alguém técnico para responder perguntas de negócio. Os dados estão espalhados e sem tratamento.

## Solução (planejada)
- Pipeline que ingere, valida e modela os dados de pedidos.
- Dashboard de KPIs.
- Chat em português que gera SQL, executa e explica o resultado, com o SQL sempre visível.

## Documentação
- [Visão do produto](docs/vision.md)
- [Decisões de arquitetura (ADRs)](docs/adr/README.md)
- [Regras de engenharia para agentes](AGENTS.md)

## Dados
- Fonte: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle), cerca de 100 mil pedidos reais anonimizados de 2016 a 2018.
- Licença: **CC BY-NC-SA 4.0**, confirmada via API do Kaggle em 2026-12-02. Uso não comercial, com atribuição à Olist.
- Os dados brutos não são versionados. O download é feito por script, e a integridade é conferida pelo SHA-256 em [`data/olist.sha256`](data/olist.sha256).

## Desenvolvimento
Pré-requisito: [uv](https://docs.astral.sh/uv/).
```bash
uv sync                          # cria o ambiente e instala as dependências
uv run pre-commit install        # ativa os checks antes de cada commit
uv run pytest                    # roda os testes
```

### Do zero, com um comando
Pré-requisitos: [uv](https://docs.astral.sh/uv/) e um token do Kaggle (kaggle.com → Settings → API → Create New Token).
```bash
git clone https://github.com/centurioncassio/lumen.git && cd lumen
cp .env.example .env               # preencha KAGGLE_API_TOKEN (e GEMINI_* para o chat)
uv sync
uv run python -m lumen.pipeline    # ingestão → dbt build → relatório de qualidade
uv run streamlit run streamlit_app.py
```
O pipeline para na primeira etapa que falhar (código de saída 1). As seções abaixo detalham cada etapa.

### Ingestão dos dados
1. Gere um token em kaggle.com → Settings → API → Create New Token.
2. Copie `.env.example` para `.env` e preencha `KAGGLE_API_TOKEN`.
3. Rode `uv run python -m lumen.ingestion`. Ele baixa só se faltar arquivo, confere os checksums e (re)carrega o schema `raw` em `data/lumen.duckdb`. É idempotente.

### Transformação (dbt)
```bash
uv run dbt build --project-dir transform --profiles-dir transform
```
- Lê `raw.*` e gera `staging.*` (views limpas) e `marts.*` (tabelas analíticas: `fct_orders` (com atraso de entrega e nota de review), `fct_order_items`, `dim_customer`, `dim_product`, `dim_seller`, `dim_date`), rodando junto os testes de qualidade.
- O banco usado é `data/lumen.duckdb`, ou o caminho indicado em `LUMEN_DUCKDB_PATH`.

### Dashboard
```bash
uv run streamlit run streamlit_app.py
```
- Lê os marts de `data/lumen.duckdb` em modo só leitura.
- KPIs: receita, pedidos, ticket médio, % de entregas atrasadas, nota média, top categorias e receita por estado, com filtro de período e alternância de tema claro/escuro (padrão escuro) na barra lateral. Cada aba cabe inteira na tela.
- Definições: receita no [ADR-0010](docs/adr/0010-definicao-de-receita.md), demais KPIs no [ADR-0011](docs/adr/0011-definicao-dos-kpis.md).

### Qualidade de dados
```bash
uv run python -m lumen.quality
```
- Roda depois do `dbt build` e mede completude, unicidade, integridade referencial e validade nos marts, além do resultado dos testes do dbt.
- Sai com código 1 se algum check obrigatório falhar, o que permite parar o pipeline.
- O mesmo relatório aparece na aba "Qualidade" do app.

### Análise: atraso × nota
- **Entregas no prazo têm nota média 4,29; atrasadas, 2,27.** A diferença é de 2,02 (IC 95%: 1,98 a 2,06).
- Com 4 a 7 dias de atraso, 68% das notas são 1 ou 2. No prazo, são 9%.
- Mede associação, não causalidade. Método, limitações e como reproduzir: [docs/analysis/atraso-vs-nota.md](docs/analysis/atraso-vs-nota.md). A análise também aparece na página "Atraso vs. nota" do app.

### IA (LLM)
- Configurada por `.env`: `LUMEN_LLM_PROVIDER` (`gemini`, `groq`, `offline` ou `hybrid`) e as chaves de cada provedor (ver `.env.example`).
- **Modo offline:** `LUMEN_LLM_PROVIDER=offline` reproduz as respostas reais gravadas em `recordings/llm.json`, sem rede nem chave. Para gravar, rode com `LUMEN_LLM_RECORD=1`. A gravação depende do prompt (que inclui o esquema dos marts): se o esquema mudar, grave de novo.
- **Modo híbrido (demo pública, ADR-0013):** `LUMEN_LLM_PROVIDER=hybrid` responde primeiro pelas gravações. Pergunta sem gravação vai ao Gemini (`GEMINI_API_KEY`/`GEMINI_MODEL`), até `LUMEN_DEMO_FREE_QUESTIONS` perguntas livres por sessão (padrão 5). Sem chave ou acima do limite, o chat avisa e sugere as perguntas de exemplo.
- **Explicação e gráfico no chat:** uma segunda chamada recebe só a pergunta, a SQL e um resumo do resultado (até 20 linhas), nunca a base. Explicação que cite número ausente desse material é descartada. O gráfico aparece para série temporal (linha) ou categorias (barras) e é omitido para valor único.
- **Cache:** a mesma pergunta ao mesmo provedor é respondida uma vez só (`data/llm_cache.json`, fora do git). Para desligar, use `LUMEN_LLM_CACHE=0`.
- O código depende só da interface `LLMProvider` ([ADR-0006](docs/adr/0006-integracao-llm.md)). Os testes usam um provedor falso e não fazem chamada real.

### Chat em SQL
- Página "Chat" do app. Pergunta em português → SQL validada → execução limitada → tabela, com a SQL sempre visível.
- Travas: [ADR-0007](docs/adr/0007-seguranca-chat-sql.md). Prompt versionado em `src/lumen/chat/prompts/`.

### Assistente conversacional (ADR-0014)
- `lumen.chat.assistant.ChatAssistant` conversa em português simples e mantém o histórico da sessão. Para obter números, chama ferramentas (`lumen.chat.tools`) que usam as regras validadas de `lumen.kpis`: resumo do negócio, receita mensal, top categorias e receita por estado. A ferramenta `consultar_sql` (com as travas do ADR-0007) fica como reserva.
- **Nenhum número inventado:** cada número da resposta precisa vir de uma ferramenta. Arredondar ("R$ 15,7 milhões"), truncar ("mais de") e mostrar taxas em % é aceito; somas e variações calculadas pelo modelo, não. A resposta que cita número sem fonte recebe um pedido de reescrita; se o erro persistir, o assistente diz que não conseguiu responder.
- **Na tela (Chat):** conversa com histórico na sessão (botão "Nova conversa"), resposta em texto com fonte maior, gráfico só para série mensal, e as ferramentas e a SQL usadas num "Ver como calculei" recolhido. A SQL nunca aparece por padrão.
- Limite medido do plano gratuito (`gemini-3.5-flash-lite`, 2026-12-03): **15 requisições por minuto**. Cada resposta usa de 2 a 4 chamadas.

### Eval do chat
- Conjunto versionado: [`evals/chat_eval_v1.json`](evals/chat_eval_v1.json), com 42 perguntas e a SQL de referência de cada uma, seguindo as definições dos ADR-0010 e ADR-0011.
- Rodar sob demanda (cada pergunta gasta cota do plano gratuito): `uv run python -m lumen.eval`. O cache fica desligado, então toda chamada é real. O relatório completo vai para `evals/results/`.
- **Execution accuracy:** o resultado do chat precisa ter o mesmo número de linhas, e cada coluna da referência precisa bater com uma coluna do chat. A comparação ignora a ordem e o nome das colunas, ignora colunas extras e compara números com 10 dígitos significativos. As linhas continuam pareadas: trocar valores entre linhas conta como erro.
- **SQL válida:** entre as perguntas em que o modelo escreveu SQL, a fração cuja SQL final passou na trava e executou. **"Não consegui":** a fração sem resposta, por falha, pedido de esclarecimento ou IA indisponível.
- Limitação conhecida: uma resposta certa em outro formato conta como erro. Ex.: `'2017-11'` no lugar da data `2017-11-01`.

| Data | Provedor/modelo | Perguntas | Execution accuracy | SQL válida | "Não consegui" | Latência média |
|---|---|---|---|---|---|---|
| 2026-12-03 | gemini:gemini-3.5-flash-lite | 42 | 88% | 100% | 5% | 2.3 s |

### Eval conversacional (chat novo × antigo)
- Conjunto: [`evals/chat_eval_conversational_v1.json`](evals/chat_eval_conversational_v1.json), com 6 conversas e 11 turnos. Mistura perguntas amplas ("situação da empresa") e de acompanhamento ("E só em 2018?"), cada turno com uma SQL de referência.
- Rodar sob demanda: `uv run python -m lumen.eval.conversational`. Roda os dois chats com o mesmo modelo, com o cache desligado. O relatório completo vai para `evals/results/`.
- **Resposta certa:** todos os valores da referência aparecem no texto. A tolerância é a mesma do grounding, que aceita arredondamento e "mil"/"milhões".
- **Números conferidos:** dos números citados no texto, a fração que bate com um KPI validado (período todo e cada ano), com a referência ou com a própria pergunta.
- O chat novo mantém o histórico. O antigo responde cada pergunta isolada, como fazia, e o texto dele é a explicação mais a tabela que mostrava.
- Limitações:
  - Uma única execução, de 11 turnos. Entre duas execuções no mesmo dia, a resposta certa do chat novo variou de 73% para 82%.
  - A latência inclui as esperas por 429 no plano gratuito (15 req/min).
  - "Números conferidos" conta como não conferido um número correto que não é KPI (ex.: média de dias de atraso, "Linhas: 1"). Isso pesa mais no chat antigo, cujo texto inclui a tabela crua.

| Data | Chat | Provedor/modelo | Turnos | Resposta certa | Números conferidos | "Não consegui" | Latência média |
|---|---|---|---|---|---|---|---|
| 2026-12-03 | novo | gemini:gemini-3.5-flash-lite | 11 | 82% | 98% | 0% | 6.8 s |
| 2026-12-03 | antigo | gemini:gemini-3.5-flash-lite | 11 | 55% | 64% | 9% | 10.0 s |

### Release do banco de marts (demo)
- `uv run python -m lumen.release <tag> --publish` exporta só o schema `marts` para `dist/lumen_marts.duckdb` (sem raw nem staging) e publica o arquivo como asset da GitHub Release `<tag>` ([ADR-0009](docs/adr/0009-deploy.md)).
- O checksum fica fixado em [`deploy/marts_release.json`](deploy/marts_release.json), que é versionado. Sem `--publish`, o comando só gera o arquivo e atualiza o pin.
- **No deploy:** se o banco (`LUMEN_DUCKDB_PATH`, padrão `data/lumen.duckdb`) não existir, o app baixa o asset fixado no pin, confere o sha256 e só então abre. Com checksum errado, nada é aberto. Para repo privado, use `GITHUB_TOKEN` (com leitura de conteúdo). `LUMEN_RELEASE_REPO` troca o repositório.

### Amostra para testes
- `tests/fixtures/olist_sample/` guarda 500 pedidos selecionados de forma determinística, com clientes, itens, pagamentos, reviews, produtos e vendedores relacionados. Não há chaves órfãs.
- A geolocalização é limitada a 5 linhas por prefixo de CEP.
- Testes e CI usam essa amostra sem baixar nada.
- Regerar: `uv run python -m lumen.ingestion.sample`, que exige a ingestão completa feita antes.
