# Lumen — Plataforma de Dados + BI com Assistente de IA

> Um gestor pergunta em português ("como foram as vendas em 2017?") e recebe a resposta em segundos, com números conferidos e o cálculo à vista, sem depender de alguém técnico.

[![CI](https://github.com/centurioncassio/lumen/actions/workflows/ci.yml/badge.svg)](https://github.com/centurioncassio/lumen/actions/workflows/ci.yml)
[![Demo no Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://lumen-vertex.streamlit.app)

**Demo pública:** [lumen-vertex.streamlit.app](https://lumen-vertex.streamlit.app), sem login. As 4 perguntas de exemplo respondem pelas gravações; perguntas livres usam o Gemini, com limite por sessão e teto diário ([ADR-0013](docs/adr/0013-llm-na-demo-publica.md)). Sem visitas, o app dorme; o primeiro acesso pode levar alguns segundos para acordar.

**Vídeo de demonstração:** [post no LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7534836126759424001/), com o roteiro em [docs/video/](docs/video/roteiro.md).

## Em 30 segundos
- **Problema:** na Vertex Store (e-commerce fictício, com dados reais da Olist), qualquer pergunta de negócio depende de um analista. Os dados ficam espalhados em 9 tabelas brutas, sem garantia de qualidade.
- **Solução, ponta a ponta:**
  - pipeline reprodutível com um comando (download com checksum, DuckDB, modelo em estrela com dbt);
  - checks de qualidade a cada execução;
  - dashboard de KPIs;
  - assistente de IA conversacional que responde com números das mesmas regras do dashboard.
- **Confiança medida, não prometida:**
  - toda resposta do chat passa por uma trava que bloqueia número sem fonte;
  - o cálculo fica em "Ver como calculei";
  - a qualidade do chat é medida num eval versionado.
- **Stack:** Python 3.13 · uv · DuckDB · dbt · Streamlit · Gemini (plano gratuito) · pytest · mypy strict · ruff · GitHub Actions.

| Dashboard | Assistente de IA |
|---|---|
| ![Dashboard de KPIs](docs/img/dashboard.png) | ![Resposta do assistente](docs/img/chat-resposta.png) |
| ![Qualidade de dados](docs/img/qualidade.png) | ![Tela inicial do assistente](docs/img/chat-inicio.png) |

## Arquitetura
```mermaid
flowchart LR
    K[Kaggle / Olist<br/>9 CSVs] -->|download + SHA-256| R[(DuckDB<br/>raw)]
    R -->|dbt: staging| S[(staging)]
    S -->|dbt: marts + testes| M[(marts<br/>estrela)]
    M --> Q[Relatório de<br/>qualidade]
    M --> KP[lumen.kpis<br/>regras ADR-0010/0011]
    KP --> D[Dashboard<br/>Streamlit]
    KP --> T[Ferramentas<br/>do chat]
    U((Gestor)) -->|pergunta| A[Assistente<br/>ChatAssistant]
    A <-->|tool calling| L[LLM<br/>Gemini / gravações]
    A --> T
    T -->|SQL de reserva:<br/>só SELECT, read-only| M
    A -->|trava: número<br/>sem fonte é barrado| U
```
- **Dados:** os marts ficam num arquivo DuckDB, sem servidor. No deploy, o app baixa o banco de uma GitHub Release fixada por checksum ([ADR-0009](docs/adr/0009-deploy.md)).
- **Uma regra por KPI:** dashboard e chat usam as mesmas funções de `lumen.kpis`, o que evita dois números diferentes para a mesma pergunta.
- **LLM trocável:** o código depende da interface `LLMProvider` (Gemini, Groq, offline e híbrido). Os testes não fazem chamada real.

## Resultados medidos
Todo número abaixo vem de um arquivo versionado neste repositório, com data.

| O quê | Resultado | Fonte |
|---|---|---|
| Assistente novo × chat antigo (11 turnos, perguntas amplas e de acompanhamento) | resposta certa **82%** × 55%; números conferidos **98%** × 64% | [eval conversacional, 2026-12-03](evals/results/2026-12-03-conversational-gemini_gemini-3.5-flash-lite.json) |
| Chat antigo, texto → SQL (42 perguntas com SQL de referência) | execution accuracy **88%**; SQL válida 100% | [eval v1, 2026-12-03](evals/results/2026-12-03-gemini_gemini-3.5-flash-lite.json) |
| Qualidade dos marts (99.441 pedidos, 112.650 itens) | **0 falhas**; 10 OK, 3 atenção; dbt: 61 testes OK | [relatório de qualidade, 2026-12-03](docs/quality/2026-12-03.md) |
| Atraso na entrega × nota do cliente | nota média **4,29** no prazo × **2,27** com atraso | [análise, 2026-12-03](docs/analysis/atraso-vs-nota.md) |

Modelo: `gemini-3.5-flash-lite` (plano gratuito). A execução completa e a metodologia de cada eval estão em [Eval do chat](#eval-do-chat) e [Eval conversacional](#eval-conversacional-chat-novo--antigo).

## Decisões
Cada decisão relevante tem um ADR com opções, prós e contras ([índice](docs/adr/README.md)). As que mais definem o projeto:
- [ADR-0004](docs/adr/0004-armazenamento-e-transformacao.md): DuckDB + dbt, um warehouse analítico em arquivo, testado e versionado.
- [ADR-0007](docs/adr/0007-seguranca-chat-sql.md): o chat só lê; só SELECT, com limites de linhas e tempo; nenhum número inventado.
- [ADR-0010](docs/adr/0010-definicao-de-receita.md) e [ADR-0011](docs/adr/0011-definicao-dos-kpis.md): uma definição escrita para cada KPI.
- [ADR-0013](docs/adr/0013-llm-na-demo-publica.md): na demo, as perguntas de exemplo vêm das gravações; as perguntas livres usam a IA real, com limite por sessão.
- [ADR-0014](docs/adr/0014-chat-conversacional.md): o assistente conversa e busca os números em ferramentas de KPI validadas. Motivo: num teste, o chat por SQL livre somou a receita duas vezes (fan-out).
- [ADR-0012](docs/adr/0012-merge-autonomo-com-revisor.md): processo com agentes de IA. Uma issue por PR, CI verde e revisor independente antes do merge.

## Limitações
- **Dados estáticos:** Olist, de 2016 a 2018, com licença CC BY-NC-SA 4.0 (uso não comercial).
- **O assistente erra:** acertou 82% das respostas no eval conversacional. Um erro medido: perguntas sem ferramenta própria caem na SQL de reserva, que pode usar outra definição. A trava bloqueia número sem fonte, mas não garante que a pergunta foi bem entendida.
- **Evals pequenos:** 11 turnos e 42 perguntas, cada um com uma única execução. O LLM varia entre execuções, então diferenças pequenas não são conclusivas.
- **Plano gratuito do LLM:** 15 requisições por minuto ([medido na #74](../../issues/74)). Cada resposta usa várias chamadas, e no limite o chat espera o tempo pedido pelo provedor.
- **Análise atraso × nota:** mede associação, não causalidade.
- **Um usuário por vez:** sem login nem multiusuário, por escolha de escopo ([visão](docs/vision.md)).

## Roadmap para produção
O que ficou fora do escopo de portfólio ([visão](docs/vision.md)) e seria o próximo passo numa empresa:
- **Ingestão incremental e agendada:** orquestrador (Dagster ou Airflow) no lugar do comando único, com alertas quando um check de qualidade falhar.
- **Warehouse gerenciado:** o mesmo projeto dbt em BigQuery ou Snowflake, trocando só o adapter. Os KPIs continuam em SQL testado.
- **Autenticação e permissões:** login (SSO) e acesso por papel aos dados do chat.
- **LLM em produção:**
  - plano pago com limite global e por usuário (hoje o limite é por sessão);
  - monitoramento de custo e latência;
  - registro das conversas para auditoria.
- **Eval contínuo:**
  - conjunto maior, com várias execuções por versão e intervalo de confiança;
  - rodar a cada mudança de prompt ou modelo, barrando regressão no CI;
  - juiz por LLM para avaliar o texto.
- **Mais ferramentas de KPI:** cobrir as perguntas que hoje caem na SQL de reserva, a maior fonte de erro medida.

## Documentação
- [Mapa do projeto](docs/map/index.html): camadas, fluxos, status e docs resumidas (abra o `index.html` localmente)
- [Visão do produto](docs/vision.md)
- [Decisões de arquitetura (ADRs)](docs/adr/README.md)
- [Regras de engenharia para agentes](AGENTS.md)

## Dados
- Fonte: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle), cerca de 100 mil pedidos reais anonimizados de 2016 a 2018.
- Licença: **CC BY-NC-SA 4.0**, confirmada via API do Kaggle em 2026-12-02. Uso não comercial, com atribuição à Olist.
- Os dados brutos não são versionados. O download é feito por script, e a integridade é conferida pelo SHA-256 em [`data/olist.sha256`](data/olist.sha256).

## Como rodar
Pré-requisito: [uv](https://docs.astral.sh/uv/).
```bash
uv sync                          # cria o ambiente e instala as dependências
uv run pre-commit install        # ativa os checks antes de cada commit
uv run pytest                    # roda os testes
```

### Ver a demo localmente, sem credenciais
```bash
git clone https://github.com/centurioncassio/lumen.git && cd lumen
uv sync
LUMEN_LLM_PROVIDER=hybrid uv run streamlit run streamlit_app.py   # ou copie o .env.example para .env
```
- Sem `data/lumen.duckdb`, o app baixa os marts da GitHub Release pública, fixada por checksum (`deploy/marts_release.json`, `src/lumen/release/fetch.py`).
- Em modo `hybrid` sem `GEMINI_API_KEY`, as perguntas de exemplo respondem pelas gravações (`recordings/llm.json`).

### Do zero, com o pipeline completo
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
- **Modo híbrido (demo pública, ADR-0013):** `LUMEN_LLM_PROVIDER=hybrid` responde primeiro pelas gravações. Pergunta sem gravação vai ao Gemini (`GEMINI_API_KEY`/`GEMINI_MODEL`), até `LUMEN_DEMO_FREE_QUESTIONS` perguntas livres por sessão (padrão 5) e até `LUMEN_DEMO_DAILY_FREE_QUESTIONS` por dia (UTC) somando todas as sessões do processo (padrão 100; premissa, não medição: cada pergunta livre faz até 7 chamadas ao Gemini). Recarregar a página não zera o teto diário. Sem chave ou acima de um dos limites, o chat avisa e sugere as perguntas de exemplo.
- **Explicação e gráfico no chat antigo:** uma segunda chamada recebe só a pergunta, a SQL e um resumo do resultado (até 20 linhas), nunca a base. Explicação que cite número ausente desse material é descartada. O gráfico aparece para série temporal (linha) ou categorias (barras) e é omitido para valor único.
- **Cache:** a mesma pergunta ao mesmo provedor é respondida uma vez só (`data/llm_cache.json`, fora do git). Para desligar, use `LUMEN_LLM_CACHE=0`.
- O código depende só da interface `LLMProvider` ([ADR-0006](docs/adr/0006-integracao-llm.md)). Os testes usam um provedor falso e não fazem chamada real.

### Chat em SQL (versão anterior, mantida para comparação)
- `lumen.chat.service.ChatService`: pergunta em português → SQL validada → execução limitada → tabela. Foi a tela do chat até o ADR-0014 e hoje é usado no eval como base de comparação.
- Travas: [ADR-0007](docs/adr/0007-seguranca-chat-sql.md). Prompt versionado em `src/lumen/chat/prompts/`.

### Assistente conversacional (ADR-0014)
- `lumen.chat.assistant.ChatAssistant` conversa em português simples e mantém o histórico da sessão. Para obter números, chama ferramentas (`lumen.chat.tools`) que usam as regras validadas de `lumen.kpis`: resumo do negócio, receita mensal, top categorias e receita por estado. A ferramenta `consultar_sql` (com as travas do ADR-0007) fica como reserva.
- **Nenhum número inventado:** cada número da resposta precisa vir de uma ferramenta. Arredondar ("R$ 15,7 milhões"), truncar ("mais de") e mostrar taxas em % é aceito; somas e variações calculadas pelo modelo, não. A resposta que cita número sem fonte recebe um pedido de reescrita; se o erro persistir, o assistente diz que não conseguiu responder.
- **Na tela (Chat):**
  - tela inicial com a pergunta no centro e as perguntas de exemplo clicáveis;
  - conversa com histórico na sessão ("Nova conversa" no menu) e sugestões de acompanhamento;
  - gráfico só para série mensal;
  - as ferramentas e a SQL usadas ficam num "Ver como calculei" recolhido. A SQL nunca aparece por padrão.
- Limite do plano gratuito (`gemini-3.5-flash-lite`, [medido na #74](../../issues/74)): **15 requisições por minuto**. Cada resposta usa várias chamadas (uma por rodada de ferramentas).

### Eval do chat
- Conjunto versionado: [`evals/chat_eval_v1.json`](evals/chat_eval_v1.json), com 42 perguntas e a SQL de referência de cada uma, seguindo as definições dos ADR-0010 e ADR-0011.
- Rodar sob demanda (cada pergunta gasta cota do plano gratuito): `LUMEN_LLM_PROVIDER=gemini uv run python -m lumen.eval` (o eval chama um provedor real: `gemini` ou `groq`; `hybrid` e `offline` não servem). O cache fica desligado, então toda chamada é real. O relatório completo vai para `evals/results/`.
- **Execution accuracy:** o resultado do chat precisa ter o mesmo número de linhas, e cada coluna da referência precisa bater com uma coluna do chat. A comparação ignora a ordem e o nome das colunas, ignora colunas extras e compara números com 10 dígitos significativos. As linhas continuam pareadas: trocar valores entre linhas conta como erro.
- **SQL válida:** entre as perguntas em que o modelo escreveu SQL, a fração cuja SQL final passou na trava e executou. **"Não consegui":** a fração sem resposta, por falha, pedido de esclarecimento ou IA indisponível.
- Limitação conhecida: uma resposta certa em outro formato conta como erro. Ex.: `'2017-11'` no lugar da data `2017-11-01`.

| Data | Provedor/modelo | Perguntas | Execution accuracy | SQL válida | "Não consegui" | Latência média |
|---|---|---|---|---|---|---|
| 2026-12-03 | gemini:gemini-3.5-flash-lite | 42 | 88% | 100% | 5% | 2.3 s |

### Eval conversacional (chat novo × antigo)
- Conjunto: [`evals/chat_eval_conversational_v1.json`](evals/chat_eval_conversational_v1.json), com 6 conversas e 11 turnos. Mistura perguntas amplas ("situação da empresa") e de acompanhamento ("E só em 2018?"), cada turno com uma SQL de referência.
- Rodar sob demanda: `LUMEN_LLM_PROVIDER=gemini uv run python -m lumen.eval.conversational` (provedor real, como no eval acima). Roda os dois chats com o mesmo modelo, com o cache desligado. O relatório completo vai para `evals/results/`.
- **Resposta certa:** todos os valores da referência aparecem no texto. A tolerância é a mesma do grounding, que aceita arredondamento e "mil"/"milhões".
- **Números conferidos:** dos números citados no texto, a fração que bate com um KPI validado (período todo e cada ano), com a referência ou com a própria pergunta.
- O chat novo mantém o histórico. O antigo responde cada pergunta isolada, como fazia, e o texto dele é a explicação mais a tabela que mostrava.
- Limitações:
  - Uma única execução, de 11 turnos. O LLM varia entre execuções; o resultado de uma execução não é um intervalo de confiança.
  - A latência inclui as esperas por 429 no plano gratuito.
  - "Números conferidos" conta como não conferido um número correto que não é KPI (ex.: média de dias de atraso, "Linhas: 1"). Isso pesa mais no chat antigo, cujo texto inclui a tabela crua.

| Data | Chat | Provedor/modelo | Turnos | Resposta certa | Números conferidos | "Não consegui" | Latência média |
|---|---|---|---|---|---|---|---|
| 2026-12-03 | novo | gemini:gemini-3.5-flash-lite | 11 | 82% | 98% | 0% | 6.8 s |
| 2026-12-03 | antigo | gemini:gemini-3.5-flash-lite | 11 | 55% | 64% | 9% | 10.0 s |

### Deploy da demo (Streamlit Community Cloud)
1. Em [share.streamlit.io](https://share.streamlit.io), crie o app a partir deste repositório, com branch `main` e arquivo `streamlit_app.py`.
2. Em "Advanced settings", escolha **Python 3.13** (o projeto exige `>=3.13`). As dependências vêm do `uv.lock`.
3. Em "Secrets", cole [`deploy/streamlit_secrets.example.toml`](deploy/streamlit_secrets.example.toml) preenchido. O app copia os secrets para variáveis de ambiente, as mesmas do `.env`.
4. Repositório privado: o app nasce privado. Para a demo pública, use Settings → Sharing → "This app is public".
- Na primeira visita, o app baixa o banco de marts da release fixada e confere o checksum (ver abaixo). As perguntas de exemplo respondem pelas gravações, sem gastar cota.

### Release do banco de marts (demo)
- `uv run python -m lumen.release <tag> --publish` exporta só o schema `marts` para `dist/lumen_marts.duckdb` (sem raw nem staging) e publica o arquivo como asset da GitHub Release `<tag>` ([ADR-0009](docs/adr/0009-deploy.md)).
- O checksum fica fixado em [`deploy/marts_release.json`](deploy/marts_release.json), que é versionado. Sem `--publish`, o comando só gera o arquivo e atualiza o pin.
- **No deploy:** se o banco (`LUMEN_DUCKDB_PATH`, padrão `data/lumen.duckdb`) não existir, o app baixa o asset fixado no pin, confere o sha256 e só então abre. Com checksum errado, nada é aberto. Para repo privado, use `GITHUB_TOKEN` (com leitura de conteúdo). `LUMEN_RELEASE_REPO` troca o repositório.

### Amostra para testes
- `tests/fixtures/olist_sample/` guarda 500 pedidos selecionados de forma determinística, com clientes, itens, pagamentos, reviews, produtos e vendedores relacionados. Não há chaves órfãs.
- A geolocalização é limitada a 5 linhas por prefixo de CEP.
- Testes e CI usam essa amostra sem baixar nada.
- Regerar: `uv run python -m lumen.ingestion.sample`, que exige a ingestão completa feita antes.

## Licença
- **Código:** [MIT](LICENSE).
- **Dados da Olist:** continuam sob CC BY-NC-SA 4.0 (uso não comercial, com atribuição), inclusive a amostra em `tests/fixtures/`. A licença MIT não se aplica a eles.
