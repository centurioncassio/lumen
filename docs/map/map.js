window.PROJECT_MAP = {
  "project": "Lumen",
  "tagline": "Transforma dados brutos de vendas em números confiáveis, num painel e num chat em português.",
  "updated": "2026-12-05",
  "repo": "https://github.com/centurioncassio/lumen",
  "milestones": [
    {
      "id": "M0",
      "title": "Fundação",
      "closed": 10,
      "total": 10
    },
    {
      "id": "M1",
      "title": "Fatia vertical",
      "closed": 6,
      "total": 6
    },
    {
      "id": "M2",
      "title": "Completo",
      "closed": 11,
      "total": 11
    },
    {
      "id": "M3",
      "title": "Vitrine",
      "closed": 22,
      "total": 24
    }
  ],
  "coverage": {
    "include": [
      "src/lumen/**/*.py",
      "transform/models/**/*.sql",
      "streamlit_app.py"
    ],
    "exclude": [
      "**/__init__.py"
    ]
  },
  "phases": [
    {
      "id": "preparar",
      "title": "Preparar os dados",
      "when": "Roda uma vez, por comando",
      "summary": "Do arquivo bruto até tabelas limpas, testadas e prontas para perguntas."
    },
    {
      "id": "responder",
      "title": "Responder ao usuário",
      "when": "Roda a cada clique ou pergunta",
      "summary": "Calcula os números com regras oficiais e mostra no painel ou no chat."
    },
    {
      "id": "publicar",
      "title": "Publicar",
      "when": "Roda a cada versão",
      "summary": "Leva o app e os dados prontos para a demo na internet."
    }
  ],
  "layers": [
    {
      "id": "fontes",
      "phase": "preparar",
      "title": "De onde vem o dado",
      "tech": "Olist · CSV",
      "components": [
        {
          "id": "kaggle",
          "title": "Dataset Olist",
          "tech": "Kaggle · CSV",
          "status": "done",
          "summary": "Vendas reais e anônimas de um e-commerce brasileiro",
          "what": "Base pública da Olist com 9 arquivos: pedidos, itens, pagamentos, avaliações, clientes, vendedores, produtos, localização e categorias.",
          "why": "Dado real tem as falhas que um dado inventado não tem. A Vertex Store é a empresa fictícia que dá contexto de negócio a ele.",
          "how": "Baixado por script com a credencial KAGGLE_API_TOKEN do .env. Fica fora do git, em data/.",
          "adrs": [],
          "issues": [
            20
          ],
          "files": [
            "src/lumen/ingestion/sources.py"
          ]
        },
        {
          "id": "sample",
          "title": "Amostra pequena",
          "tech": "CSV no git",
          "status": "done",
          "summary": "Um pedaço da base, guardado no projeto para os testes",
          "what": "Uma fatia da Olist que mantém as relações entre as tabelas: todo item aponta para um pedido que existe.",
          "why": "Os testes automáticos rodam o processo inteiro sem baixar a base completa e sem senha.",
          "how": "Gerada por sample.py e versionada em tests/fixtures/olist_sample, com checksum.",
          "adrs": [],
          "issues": [
            21
          ],
          "files": [
            "src/lumen/ingestion/sample.py",
            "tests/fixtures/olist_sample/"
          ]
        }
      ]
    },
    {
      "id": "ingestao",
      "phase": "preparar",
      "title": "Trazer para o banco",
      "tech": "Ingestão · Python",
      "learn": "Ingestão é trazer o dado como ele é, sem mexer. A limpeza fica para depois. Assim o original continua guardado, e qualquer regra de limpeza pode ser refeita do zero. No mercado isso se chama ELT: Extract e Load primeiro, Transform depois.",
      "components": [
        {
          "id": "download",
          "title": "Download",
          "tech": "Python · Kaggle API",
          "status": "done",
          "summary": "Baixa a base, só se ela ainda não estiver no computador",
          "what": "Busca os arquivos da Olist no Kaggle.",
          "why": "Regra do projeto: dado bruto nunca vai para o git; é sempre obtido por script.",
          "how": "kaggle.py baixa; pipeline.py pula o passo quando os arquivos já existem.",
          "adrs": [],
          "issues": [
            20
          ],
          "files": [
            "src/lumen/ingestion/kaggle.py",
            "src/lumen/ingestion/pipeline.py",
            "src/lumen/ingestion/__main__.py"
          ]
        },
        {
          "id": "checksums",
          "title": "Conferência",
          "tech": "SHA-256",
          "status": "done",
          "summary": "Confere se cada arquivo é exatamente o esperado",
          "what": "Compara a impressão digital (hash) de cada arquivo com uma lista guardada no projeto.",
          "why": "Garante que todo mundo trabalha sobre o mesmo dado. Sem isso, os números podem mudar sem ninguém perceber.",
          "how": "checksums.py compara o SHA-256 com o manifesto versionado. Se não bate, a ingestão para.",
          "adrs": [],
          "issues": [
            20
          ],
          "files": [
            "src/lumen/ingestion/checksums.py"
          ]
        },
        {
          "id": "load_raw",
          "title": "Carga",
          "tech": "Python → DuckDB",
          "status": "done",
          "summary": "Copia os arquivos para o banco, sem alterar nada",
          "what": "Cria no banco uma tabela para cada arquivo, na área raw (bruto).",
          "why": "É o ponto de partida da limpeza. O bruto fica idêntico à fonte.",
          "how": "load.py é idempotente: rodar duas vezes dá o mesmo resultado que rodar uma.",
          "adrs": [
            "0004"
          ],
          "issues": [
            20
          ],
          "files": [
            "src/lumen/ingestion/load.py"
          ]
        }
      ]
    },
    {
      "id": "armazenamento",
      "phase": "preparar",
      "title": "Guardar",
      "tech": "Armazenamento · DuckDB",
      "learn": "DuckDB é um banco de dados que roda dentro do próprio programa, como um arquivo. É feito para análise: somar e agrupar milhões de linhas é rápido. Não tem servidor para instalar.",
      "components": [
        {
          "id": "duckdb",
          "title": "Banco lumen.duckdb",
          "tech": "DuckDB",
          "status": "done",
          "summary": "Um arquivo com o dado bruto, o limpo e o pronto",
          "what": "Um único arquivo dividido em três áreas: bruto (raw), limpo (staging) e pronto para negócio (marts).",
          "why": "Zero infraestrutura, rápido para análise, e pequeno o bastante para publicar junto com a demo.",
          "how": "A ingestão escreve no raw; o dbt lê o raw e escreve staging e marts no mesmo arquivo. O app abre o banco só para leitura.",
          "question": "Com muitos usuários escrevendo ao mesmo tempo, um arquivo único não aguenta. Em produção, o caminho seria um warehouse (BigQuery, Snowflake, Postgres), e os modelos do dbt mudariam pouco.",
          "adrs": [
            "0004"
          ],
          "issues": [
            20,
            22
          ],
          "files": [
            "src/lumen/settings.py"
          ]
        }
      ]
    },
    {
      "id": "transformacao",
      "phase": "preparar",
      "title": "Limpar e organizar",
      "tech": "Transformação · dbt",
      "learn": "dbt é a ferramenta que organiza a limpeza do dado. Cada passo é um arquivo .sql com uma consulta. O dbt cria a tabela no banco, descobre sozinho a ordem certa (uma tabela que depende de outra roda depois dela), testa o resultado e desenha o caminho do dado. Ele não traz nem leva dado: trabalha dentro do banco. No Lumen, o Python traz o bruto e o comando `dbt build` faz o resto.",
      "components": [
        {
          "id": "dbt_staging",
          "title": "Limpeza",
          "tech": "dbt staging · 8 views",
          "status": "done",
          "summary": "Limpa cada tabela: nomes, tipos e textos",
          "what": "Uma consulta para cada tabela bruta (pedidos, itens, pagamentos, avaliações, clientes, vendedores, produtos, categorias).",
          "why": "Concentra toda a bagunça da fonte num lugar só. Nada acima dela lê o dado bruto.",
          "how": "Modelos stg_* que leem o raw via source() (em _sources.yml). Materializados como view: não ocupam espaço e sempre refletem o raw.",
          "adrs": [
            "0004"
          ],
          "issues": [
            22,
            33
          ],
          "files": [
            "transform/models/staging/"
          ]
        },
        {
          "id": "dbt_marts",
          "title": "Tabelas de negócio",
          "tech": "dbt marts · 6 tabelas",
          "status": "done",
          "summary": "Tabelas prontas para responder perguntas de negócio",
          "what": "Duas tabelas de fatos (pedidos e itens, com os valores) e quatro de contexto (cliente, produto, vendedor, data).",
          "why": "É o formato padrão do mercado para análise: toda pergunta vira a junção de um fato com o seu contexto. Também facilita para a IA escrever SQL certo.",
          "learn": "Modelo estrela: uma tabela de fatos no centro (pedidos, com valores) ligada às tabelas de contexto em volta (cliente, produto, data). Desenhado, parece uma estrela.",
          "how": "fct_orders, fct_order_items, dim_customer, dim_product, dim_seller e dim_date. Leem o staging via ref(). Materializados como tabela, para consulta rápida.",
          "adrs": [
            "0004",
            "0010"
          ],
          "issues": [
            22,
            33
          ],
          "files": [
            "transform/models/marts/"
          ]
        },
        {
          "id": "dbt_tests",
          "title": "Testes do dado",
          "tech": "dbt test",
          "status": "done",
          "summary": "Barra dado errado antes de chegar ao app",
          "what": "Regras que todo dado precisa cumprir: sem vazio onde não pode, sem duplicado, e toda referência apontando para algo que existe.",
          "why": "Se um teste falha, nada que depende daquele dado é construído.",
          "how": "Testes genéricos (not_null, unique, relationships) em _staging.yml e _marts.yml, mais 3 testes SQL em transform/tests.",
          "adrs": [
            "0004"
          ],
          "issues": [
            22,
            33
          ],
          "files": [
            "transform/models/marts/_marts.yml",
            "transform/tests/",
            "tests/transform/test_dbt_build.py"
          ]
        }
      ]
    },
    {
      "id": "qualidade",
      "phase": "preparar",
      "title": "Conferir a qualidade",
      "tech": "Qualidade · Python",
      "components": [
        {
          "id": "quality_report",
          "title": "Relatório de qualidade",
          "tech": "Python · Markdown",
          "status": "done",
          "summary": "Mostra quanto dado tem problema e onde",
          "what": "Conta as linhas com problema em cada verificação. Erro grave precisa dar zero; um aviso marca uma falha conhecida da fonte, que fica visível em vez de escondida.",
          "why": "O teste do dbt só diz se passou. O relatório mostra quanto e onde, para uma pessoa ler.",
          "how": "quality/report.py roda sobre os marts, então funciona também no banco da demo. Exemplo em docs/quality/.",
          "adrs": [
            "0004"
          ],
          "issues": [
            34
          ],
          "files": [
            "src/lumen/quality/",
            "docs/quality/2026-12-03.md"
          ]
        }
      ]
    },
    {
      "id": "negocio",
      "phase": "responder",
      "title": "Calcular os números",
      "tech": "Regras de negócio · Python",
      "components": [
        {
          "id": "kpis",
          "title": "Regras dos indicadores",
          "tech": "lumen.kpis",
          "status": "done",
          "summary": "A regra oficial de cada número: receita, ticket, atraso, nota",
          "what": "O cálculo de cada indicador do negócio, sempre filtrado pela data da compra.",
          "why": "Painel e chat usam o mesmo cálculo, então os números nunca divergem.",
          "how": "revenue.py, overview.py e period.py, com SQL sobre os marts.",
          "question": "A receita exclui pedidos cancelados, mas a nota média inclui (ADR-0011). Faz sentido para o gestor?",
          "adrs": [
            "0010",
            "0011"
          ],
          "issues": [
            23,
            35
          ],
          "files": [
            "src/lumen/kpis/"
          ]
        },
        {
          "id": "analysis",
          "title": "Atraso × avaliação",
          "tech": "Ciência de dados",
          "status": "done",
          "summary": "Mede quanto o atraso na entrega derruba a nota do cliente",
          "what": "Compara a nota dada pelos clientes que receberam no prazo com a dos que receberam atrasado.",
          "why": "Responde a uma pergunta real de gestor usando as mesmas tabelas, sem processo paralelo.",
          "how": "analysis/delay_review.py; resultado em docs/analysis/atraso-vs-nota.md.",
          "adrs": [
            "0008"
          ],
          "issues": [
            39
          ],
          "files": [
            "src/lumen/analysis/",
            "docs/analysis/atraso-vs-nota.md"
          ]
        }
      ]
    },
    {
      "id": "ia",
      "phase": "responder",
      "title": "Entender a pergunta",
      "tech": "IA · LLM",
      "learn": "A IA nunca lê o banco nem faz conta. Ela só escolhe qual cálculo pronto usar (por exemplo, \"receita por estado\") e, no fim, escreve a resposta. Quem calcula é o código. Depois, o código confere se todo número do texto veio de um cálculo de verdade. Essa técnica se chama function calling (ou tool use).",
      "components": [
        {
          "id": "assistant",
          "title": "Assistente",
          "tech": "function calling",
          "status": "done",
          "summary": "Conversa e decide qual cálculo usar",
          "what": "Recebe a pergunta, pede à IA que escolha o cálculo, executa e devolve uma resposta em português simples. Lembra a conversa.",
          "why": "Perguntas amplas são as mais comuns e as que mais erram com SQL livre. Os cálculos prontos já foram testados.",
          "how": "chat/assistant.py; a trava grounding.py rejeita a resposta com número que nenhum cálculo devolveu. Prompts versionados em chat/prompts/.",
          "adrs": [
            "0014"
          ],
          "issues": [
            69,
            70,
            78,
            81,
            113
          ],
          "files": [
            "src/lumen/chat/assistant.py",
            "src/lumen/chat/grounding.py",
            "src/lumen/chat/prompts/"
          ]
        },
        {
          "id": "tools",
          "title": "Cálculos disponíveis",
          "tech": "tools · KPIs + SQL",
          "status": "done",
          "summary": "Cálculos prontos; SQL livre só se nenhum servir",
          "what": "O cardápio que a IA pode pedir: resumo, série mensal, categorias, estados e, como reserva, uma consulta SQL livre.",
          "why": "Cálculo auditável: cada resposta mostra, recolhido em \"Ver como calculei\", o que foi executado.",
          "how": "chat/tools.py valida os argumentos enviados pela IA antes de executar.",
          "adrs": [
            "0014"
          ],
          "issues": [
            69,
            81
          ],
          "files": [
            "src/lumen/chat/tools.py"
          ]
        },
        {
          "id": "sql_guard",
          "title": "Travas de segurança",
          "tech": "sqlglot · read-only",
          "status": "done",
          "summary": "Impede que um SQL escrito pela IA faça estrago",
          "what": "Várias travas independentes: banco só para leitura, só consultas de leitura, só nas tabelas de negócio, limite de linhas e de tempo.",
          "why": "Texto gerado por IA não é confiável. Se uma trava falhar, as outras seguram.",
          "how": "guard.py (validação com sqlglot) e executor.py (limites), usados pela ferramenta de SQL; conexão endurecida em settings.py. service.py e prompt.py são o caminho SQL antigo (com uma autocorreção), usado hoje pelo eval.",
          "adrs": [
            "0007"
          ],
          "issues": [
            25
          ],
          "files": [
            "src/lumen/chat/guard.py",
            "src/lumen/chat/executor.py",
            "src/lumen/chat/service.py",
            "src/lumen/chat/prompt.py"
          ]
        },
        {
          "id": "llm_provider",
          "title": "Conexão com a IA",
          "tech": "Gemini · Groq · offline",
          "status": "done",
          "summary": "Liga o chat ao Gemini, ao Groq ou a respostas gravadas",
          "what": "Um encaixe único para qualquer IA: Gemini (principal), Groq (reserva), respostas gravadas e uma IA falsa para os testes.",
          "why": "Custo zero, testes sem internet e uma demo que funciona mesmo com a IA fora do ar.",
          "how": "llm/provider.py define o contrato; factory.py escolhe pelo .env; retry.py espera no limite de uso (429); store.py faz cache em disco com escrita atômica.",
          "adrs": [
            "0006"
          ],
          "issues": [
            24,
            36,
            74,
            114,
            116,
            120
          ],
          "files": [
            "src/lumen/llm/"
          ]
        },
        {
          "id": "demo_mode",
          "title": "Modo demo",
          "tech": "híbrido + cota",
          "status": "done",
          "summary": "Usa a resposta gravada antes de gastar a cota da IA",
          "what": "Pergunta já gravada é respondida sem IA. Pergunta nova vai à IA, até um limite por sessão e um limite diário da demo inteira.",
          "why": "As perguntas do roteiro nunca falham, e a cota gratuita fica protegida.",
          "how": "chat/demo.py (HybridChat) envolve o assistente; quota.py guarda o limite diário.",
          "adrs": [
            "0013"
          ],
          "issues": [
            65,
            115
          ],
          "files": [
            "src/lumen/chat/demo.py",
            "src/lumen/chat/quota.py"
          ]
        }
      ]
    },
    {
      "id": "interface",
      "phase": "responder",
      "title": "Mostrar",
      "tech": "Interface · Streamlit",
      "components": [
        {
          "id": "dashboard",
          "title": "Painel",
          "tech": "Streamlit · Altair",
          "status": "done",
          "summary": "Indicadores e gráficos, com filtro de período",
          "what": "Página com os indicadores principais e gráficos de receita, categorias e estados. Tema claro e escuro.",
          "why": "Streamlit é o padrão para ferramenta interna de dados e entrega rápido em Python.",
          "how": "dashboard/app.py, charts.py e theme.py; consultas em cache e carregamento sob demanda.",
          "adrs": [
            "0005",
            "0011"
          ],
          "issues": [
            23,
            35,
            43,
            46,
            48,
            50
          ],
          "files": [
            "src/lumen/dashboard/"
          ]
        },
        {
          "id": "chat_ui",
          "title": "Chat",
          "tech": "Streamlit",
          "status": "done",
          "summary": "Resposta em texto; o cálculo aparece se pedir",
          "what": "Conversa no estilo assistente: texto primeiro e \"Ver como calculei\" recolhido. Quando a resposta usa a receita mensal, mostra um gráfico de linha.",
          "why": "O usuário principal é um gestor: texto primeiro, código só se ele quiser ver.",
          "how": "Página do chat em dashboard/app.py; o gráfico vem de dashboard/charts.py. chat/chart.py é uma regra antiga de gráfico automático, sem uso no app (issue #129).",
          "adrs": [
            "0014"
          ],
          "issues": [
            37,
            84,
            92,
            94,
            103,
            129
          ],
          "files": [
            "src/lumen/dashboard/app.py",
            "src/lumen/chat/chart.py"
          ]
        }
      ]
    },
    {
      "id": "entrega",
      "phase": "publicar",
      "title": "Publicar",
      "tech": "Entrega",
      "components": [
        {
          "id": "release",
          "title": "Pacote de dados",
          "tech": "GitHub Release",
          "status": "done",
          "summary": "Empacota só as tabelas prontas para a demo",
          "what": "Gera um banco só com as tabelas de negócio e o publica no GitHub, com a impressão digital guardada no projeto.",
          "why": "A demo roda sem dado bruto e sem o processo de preparo, e o dado é verificado ao baixar.",
          "how": "release/export.py publica; release/fetch.py baixa ao iniciar o app e confere o hash fixado em deploy/marts_release.json.",
          "adrs": [
            "0009"
          ],
          "issues": [
            59,
            60
          ],
          "files": [
            "src/lumen/release/",
            "deploy/marts_release.json"
          ]
        },
        {
          "id": "deploy",
          "title": "Demo na internet",
          "tech": "Streamlit Cloud",
          "status": "done",
          "summary": "O app no ar, atualizado a cada mudança na main",
          "what": "O Lumen publicado no Streamlit Community Cloud.",
          "why": "Gratuito, nativo para Streamlit, e abre num clique.",
          "how": "streamlit_app.py carrega os segredos, garante o banco e desenha o app.",
          "adrs": [
            "0009",
            "0013"
          ],
          "issues": [
            61
          ],
          "files": [
            "streamlit_app.py",
            "deploy/streamlit_secrets.example.toml"
          ]
        },
        {
          "id": "vitrine",
          "title": "README e vídeo",
          "tech": "docs",
          "status": "doing",
          "summary": "README pronto; vídeo de demonstração em andamento",
          "what": "README com problema, arquitetura, métricas, limitações e próximos passos, mais um vídeo narrado.",
          "why": "É o que um recrutador vê primeiro.",
          "how": "docs/video: roteiro, narração Gemini TTS e montagem por script.",
          "adrs": [],
          "issues": [
            63,
            64
          ],
          "files": [
            "README.md",
            "docs/video/"
          ]
        }
      ]
    }
  ],
  "foundation": {
    "id": "fundacao",
    "title": "Base do projeto",
    "tech": "Fundação",
    "summary": "Vale para todas as fases: como o trabalho é decidido, verificado e medido.",
    "components": [
      {
        "id": "process",
        "title": "Processo",
        "tech": "ADRs · Issues · PRs",
        "status": "done",
        "summary": "Toda decisão registrada; toda mudança revisada",
        "what": "Visão do produto, decisões registradas (ADRs), regras para os agentes e entregas em marcos M0–M3.",
        "why": "Cada decisão tem motivo escrito, e o humano decide só o que importa.",
        "how": "Um PR por issue, com evidência medida. O agente faz o merge com testes verdes e aprovação de outro agente revisor.",
        "adrs": [
          "0001",
          "0002",
          "0012",
          "0015"
        ],
        "issues": [],
        "files": [
          "docs/vision.md",
          "docs/adr/",
          "AGENTS.md",
          "docs/map/"
        ]
      },
      {
        "id": "orchestration",
        "title": "Um comando",
        "tech": "lumen.pipeline",
        "status": "done",
        "summary": "Roda toda a preparação dos dados de uma vez",
        "what": "Um comando executa trazer → limpar → conferir, e para no primeiro passo que falhar.",
        "why": "Qualquer pessoa reproduz o projeto do zero seguindo só o README.",
        "how": "`uv run python -m lumen.pipeline`: ingestão, `dbt build` como subprocesso e relatório de qualidade.",
        "adrs": [
          "0004"
        ],
        "issues": [
          62
        ],
        "files": [
          "src/lumen/pipeline/__main__.py"
        ]
      },
      {
        "id": "ci",
        "title": "Portão automático",
        "tech": "GitHub Actions",
        "status": "done",
        "summary": "Barra código fora do padrão antes de entrar",
        "what": "A cada PR, confere estilo, tipos e testes. Nada entra na main se falhar.",
        "why": "O mesmo critério para todos, humano ou agente.",
        "how": ".github/workflows/ci.yml: ruff, mypy --strict e pytest; o pre-commit roda o mesmo localmente.",
        "adrs": [
          "0003"
        ],
        "issues": [
          9
        ],
        "files": [
          ".github/workflows/ci.yml",
          ".pre-commit-config.yaml"
        ]
      },
      {
        "id": "tests",
        "title": "Testes",
        "tech": "pytest",
        "status": "done",
        "summary": "Provam que cada parte funciona",
        "what": "Um teste para cada parte do código, incluindo a preparação completa sobre a amostra e as travas do chat.",
        "why": "Funcionamento provado por teste, não por descrição.",
        "how": "tests/ espelha src/lumen; IA falsa, sem internet.",
        "adrs": [
          "0003"
        ],
        "issues": [],
        "files": [
          "tests/"
        ]
      },
      {
        "id": "eval",
        "title": "Prova do chat",
        "tech": "eval set",
        "status": "done",
        "summary": "Mede se o chat acerta as respostas",
        "what": "Uma lista de perguntas com a resposta certa conhecida; o chat responde e o resultado é comparado.",
        "why": "\"O chat responde certo\" é critério de sucesso do produto e precisa de número medido.",
        "how": "eval/runner.py e conversational.py; resultados datados em evals/results/.",
        "adrs": [
          "0014"
        ],
        "issues": [
          38,
          71
        ],
        "files": [
          "evals/",
          "src/lumen/eval/",
          "src/lumen/chat/explain.py"
        ]
      },
      {
        "id": "settings",
        "title": "Configuração e senhas",
        "tech": ".env · secrets",
        "status": "done",
        "summary": "Senhas fora do código; banco aberto só para leitura",
        "what": "Configuração por variável de ambiente e conexão com o banco travada para leitura.",
        "why": "Nenhuma senha no git; a mesma configuração serve no computador e na nuvem.",
        "how": "settings.py; .env.example versionado e secrets do Streamlit no deploy.",
        "adrs": [
          "0006",
          "0007"
        ],
        "issues": [],
        "files": [
          "src/lumen/settings.py",
          ".env.example"
        ]
      }
    ]
  },
  "links": [
    {
      "from": "kaggle",
      "to": "download"
    },
    {
      "from": "download",
      "to": "checksums"
    },
    {
      "from": "checksums",
      "to": "load_raw"
    },
    {
      "from": "sample",
      "to": "load_raw",
      "label": "nos testes"
    },
    {
      "from": "load_raw",
      "to": "duckdb",
      "label": "área bruta"
    },
    {
      "from": "duckdb",
      "to": "dbt_staging",
      "label": "lê o bruto"
    },
    {
      "from": "dbt_staging",
      "to": "dbt_marts"
    },
    {
      "from": "dbt_tests",
      "to": "dbt_staging",
      "label": "testa"
    },
    {
      "from": "dbt_tests",
      "to": "dbt_marts",
      "label": "testa"
    },
    {
      "from": "dbt_marts",
      "to": "quality_report"
    },
    {
      "from": "dbt_marts",
      "to": "kpis"
    },
    {
      "from": "dbt_marts",
      "to": "analysis"
    },
    {
      "from": "dbt_marts",
      "to": "sql_guard",
      "label": "só leitura"
    },
    {
      "from": "kpis",
      "to": "tools"
    },
    {
      "from": "sql_guard",
      "to": "tools",
      "label": "SQL reserva"
    },
    {
      "from": "tools",
      "to": "assistant"
    },
    {
      "from": "llm_provider",
      "to": "assistant"
    },
    {
      "from": "assistant",
      "to": "demo_mode"
    },
    {
      "from": "kpis",
      "to": "dashboard"
    },
    {
      "from": "demo_mode",
      "to": "chat_ui"
    },
    {
      "from": "dbt_marts",
      "to": "release",
      "label": "exporta"
    },
    {
      "from": "release",
      "to": "deploy",
      "label": "baixa ao iniciar"
    },
    {
      "from": "dashboard",
      "to": "deploy"
    },
    {
      "from": "chat_ui",
      "to": "deploy"
    },
    {
      "from": "orchestration",
      "to": "download"
    },
    {
      "from": "orchestration",
      "to": "dbt_staging"
    },
    {
      "from": "orchestration",
      "to": "quality_report"
    },
    {
      "from": "eval",
      "to": "assistant",
      "label": "mede"
    },
    {
      "from": "settings",
      "to": "sql_guard",
      "label": "só leitura"
    }
  ],
  "flows": [
    {
      "id": "pergunta",
      "title": "Uma pergunta no chat",
      "intro": "O gestor digita: \"Qual estado teve a maior receita em 2018?\"",
      "steps": [
        {
          "at": "chat_ui",
          "text": "O gestor digita a pergunta no chat."
        },
        {
          "at": "demo_mode",
          "text": "Na demo: se a pergunta já foi gravada, a resposta vem pronta. Se não, segue para a IA, dentro da cota."
        },
        {
          "at": "assistant",
          "text": "O assistente envia a pergunta e o cardápio de cálculos para a IA."
        },
        {
          "at": "llm_provider",
          "text": "A IA (Gemini) não calcula nada: só responde \"use receita por estado, período 2018\"."
        },
        {
          "at": "tools",
          "text": "O código confere os argumentos e executa esse cálculo."
        },
        {
          "at": "kpis",
          "text": "O cálculo segue a regra oficial da receita (ADR-0010), a mesma do painel."
        },
        {
          "at": "dbt_marts",
          "text": "Os números saem das tabelas de negócio, já limpas e testadas."
        },
        {
          "at": "assistant",
          "text": "A IA escreve a resposta, e o código confere que todo número do texto veio do cálculo."
        },
        {
          "at": "chat_ui",
          "text": "O gestor lê a resposta. O cálculo fica em \"Ver como calculei\"."
        }
      ]
    },
    {
      "id": "dado",
      "title": "Do arquivo bruto ao painel",
      "intro": "Como uma venda na base da Olist vira um número no painel.",
      "steps": [
        {
          "at": "orchestration",
          "text": "Um comando inicia toda a preparação."
        },
        {
          "at": "kaggle",
          "text": "Os arquivos da Olist são a fonte."
        },
        {
          "at": "download",
          "text": "O script baixa os arquivos, se faltarem."
        },
        {
          "at": "checksums",
          "text": "Cada arquivo é conferido pela impressão digital."
        },
        {
          "at": "load_raw",
          "text": "Os arquivos são copiados para o banco, sem alteração."
        },
        {
          "at": "dbt_staging",
          "text": "O dbt limpa cada tabela: nomes, tipos, textos."
        },
        {
          "at": "dbt_marts",
          "text": "O dbt monta as tabelas de negócio (modelo estrela)."
        },
        {
          "at": "dbt_tests",
          "text": "Os testes barram dado errado. Se falhar, para aqui."
        },
        {
          "at": "quality_report",
          "text": "O relatório mostra o que a fonte tem de estranho."
        },
        {
          "at": "kpis",
          "text": "Quando alguém abre o painel, as regras calculam os indicadores."
        },
        {
          "at": "dashboard",
          "text": "O painel mostra os números e os gráficos."
        }
      ]
    },
    {
      "id": "demo",
      "title": "Como chega à demo pública",
      "intro": "Como o app vai para a internet sem levar o dado bruto.",
      "steps": [
        {
          "at": "dbt_marts",
          "text": "As tabelas de negócio estão prontas no banco local."
        },
        {
          "at": "release",
          "text": "Só essas tabelas são empacotadas e publicadas no GitHub, com impressão digital."
        },
        {
          "at": "deploy",
          "text": "A demo baixa o pacote ao iniciar e confere a impressão digital."
        },
        {
          "at": "dashboard",
          "text": "O painel funciona sobre o pacote."
        },
        {
          "at": "chat_ui",
          "text": "O chat também, com as respostas gravadas e o limite de perguntas livres."
        }
      ]
    }
  ],
  "docs": [
    {
      "id": "visao",
      "title": "O projeto em 1 minuto",
      "source": "docs/vision.md",
      "sections": [
        {
          "h": "Problema",
          "items": [
            "Na Vertex Store (fictícia), perguntas simples de negócio dependem de um analista.",
            "Os dados estão espalhados, sem tratamento e sem garantia de qualidade."
          ]
        },
        {
          "h": "Para quem",
          "items": [
            "Gestor de negócio: quer números confiáveis rápido, sem escrever SQL.",
            "Analista: quer uma base limpa para trabalhar."
          ]
        },
        {
          "h": "O que entrega",
          "items": [
            "Preparação dos dados com testes de qualidade.",
            "Painel com receita, ticket, atraso, satisfação e região.",
            "Chat em português que nunca inventa número."
          ]
        },
        {
          "h": "Como saber se deu certo",
          "items": [
            "O chat acerta: medido num conjunto de perguntas com resposta conhecida.",
            "A preparação é confiável: testes e verificações de qualidade passando.",
            "Qualquer pessoa roda do zero com um comando, seguindo só o README."
          ]
        },
        {
          "h": "Fora do escopo",
          "items": [
            "Login e vários usuários, dados em tempo real, orquestrador (Airflow) e nuvem paga."
          ]
        },
        {
          "h": "Marcos",
          "items": [
            "M0 Fundação · M1 Ponta a ponta mínimo · M2 Completo · M3 Vitrine (README, vídeo, demo pública)."
          ]
        }
      ]
    },
    {
      "id": "regras",
      "title": "Regras do projeto",
      "source": "AGENTS.md",
      "intro": "O que todo agente de IA segue neste repositório.",
      "sections": [
        {
          "h": "Quem decide o quê",
          "items": [
            "Você decide arquitetura, escopo e prioridade.",
            "Agentes implementam uma issue por vez; outro agente revisa cada PR."
          ]
        },
        {
          "h": "Como o trabalho anda",
          "items": [
            "Issue → branch → PR com prova medida → CI verde → revisão → merge.",
            "Nunca commit direto na main.",
            "Bug fora do escopo vira issue nova, não é corrigido junto."
          ]
        },
        {
          "h": "Quando o agente para e pergunta",
          "items": [
            "Decisão fora de ADR que muda contrato, comportamento visível ou formato de dado.",
            "Teste afrouxado, prova que faltou ou revisor que reprovou sem correção óbvia.",
            "Ação irreversível fora do repositório, ou mudança de escopo ou marco."
          ]
        },
        {
          "h": "Inegociável",
          "items": [
            "Nenhum número inventado: métrica só se medida.",
            "Corrigir a causa, nunca esconder o sintoma.",
            "Senhas só no .env; dado bruto fora do git.",
            "Menor e completo vale mais que grande e pela metade."
          ]
        },
        {
          "h": "Pronto quer dizer",
          "items": [
            "Critério demonstrado com evidência, testes, CI verde, docs e mapa atualizados, nenhuma pendência solta."
          ]
        }
      ]
    },
    {
      "id": "decisoes",
      "kind": "adrs",
      "title": "Decisões tomadas",
      "source": "docs/adr/README.md",
      "intro": "Cada decisão de arquitetura, em uma linha, com o motivo e onde ela aparece no mapa."
    },
    {
      "id": "rodar",
      "title": "Como rodar",
      "source": "README.md",
      "sections": [
        {
          "h": "Ver a demo no seu computador, sem senha",
          "items": [
            "`uv sync`",
            "`LUMEN_LLM_PROVIDER=hybrid uv run streamlit run streamlit_app.py`",
            "Baixa sozinho as tabelas prontas; o chat responde as perguntas de exemplo."
          ]
        },
        {
          "h": "Do zero, com a preparação completa",
          "items": [
            "Copie .env.example para .env e preencha KAGGLE_API_TOKEN.",
            "`uv run python -m lumen.pipeline`",
            "`uv run streamlit run streamlit_app.py`"
          ]
        },
        {
          "h": "Conferir o código",
          "items": [
            "`uv run pytest` roda os testes.",
            "Os mesmos portões do CI: ruff, mypy e pytest."
          ]
        }
      ]
    }
  ],
  "adrs": {
    "0001": {
      "file": "0001-processo-de-engenharia.md",
      "title": "Processo de engenharia",
      "decision": "Trabalho em GitHub Issues por marco; decisões em ADRs; fatia ponta a ponta primeiro.",
      "why": "Processo rastreável sem burocracia, e projeto apresentável desde cedo."
    },
    "0002": {
      "file": "0002-fluxo-git.md",
      "title": "Fluxo Git",
      "decision": "Toda mudança nasce de uma issue e entra na main só por PR, com squash.",
      "why": "O erro do agente para no PR; a main fica sempre funcionando."
    },
    "0003": {
      "file": "0003-stack-base.md",
      "title": "Stack base",
      "decision": "Python 3.13 com uv, ruff, mypy estrito e pytest; código em inglês, docs em português.",
      "why": "Padrão moderno de mercado e reprodutível."
    },
    "0004": {
      "file": "0004-armazenamento-e-transformacao.md",
      "title": "DuckDB + dbt",
      "decision": "Banco DuckDB em arquivo e transformação com dbt em duas etapas: limpeza e tabelas de negócio.",
      "why": "Zero infraestrutura, e dbt é competência pedida em vagas de dados."
    },
    "0005": {
      "file": "0005-interface.md",
      "title": "Interface Streamlit",
      "decision": "Um app Streamlit para o painel e o chat.",
      "why": "Padrão para ferramenta interna de dados; entrega rápido."
    },
    "0006": {
      "file": "0006-integracao-llm.md",
      "title": "Integração com IA",
      "decision": "Gemini e Groq gratuitos atrás de um encaixe único, com modo offline e cache.",
      "why": "Custo zero, testes sem internet e demo que não cai."
    },
    "0007": {
      "file": "0007-seguranca-chat-sql.md",
      "title": "Segurança do chat",
      "decision": "Travas em camadas: banco só leitura, só SELECT, limites, e nenhum número inventado.",
      "why": "SQL escrito por IA é entrada não confiável."
    },
    "0008": {
      "file": "0008-escopo-ciencia-de-dados.md",
      "title": "Ciência de dados",
      "decision": "Medir quanto o atraso na entrega derruba a nota do cliente.",
      "why": "Pergunta real de gestor, usando as mesmas tabelas."
    },
    "0009": {
      "file": "0009-deploy.md",
      "title": "Deploy",
      "decision": "Demo no Streamlit Cloud; tabelas prontas publicadas no GitHub com checksum.",
      "why": "Gratuito, e a demo roda sem o dado bruto."
    },
    "0010": {
      "file": "0010-definicao-de-receita.md",
      "title": "Definição de receita",
      "decision": "Receita = itens + frete, sem pedidos cancelados ou indisponíveis, no mês da compra.",
      "why": "Uma regra única evita números diferentes para a mesma pergunta."
    },
    "0011": {
      "file": "0011-definicao-dos-kpis.md",
      "title": "Definição dos indicadores",
      "decision": "Todos os indicadores seguem a regra da receita; a nota média inclui cancelados.",
      "why": "Consistência, e a insatisfação de quem cancelou também conta."
    },
    "0012": {
      "file": "0012-merge-autonomo-com-revisor.md",
      "title": "Merge autônomo",
      "decision": "O agente faz o merge com CI verde, revisor independente e prova medida; o humano entra só nos gatilhos.",
      "why": "Aprovar sem ler não verifica nada; revisor e evidência verificam."
    },
    "0013": {
      "file": "0013-llm-na-demo-publica.md",
      "title": "IA na demo pública",
      "decision": "Responde pela gravação primeiro; pergunta nova usa a IA até um limite.",
      "why": "O roteiro nunca falha e a cota gratuita fica protegida."
    },
    "0014": {
      "file": "0014-chat-conversacional.md",
      "title": "Chat conversacional",
      "decision": "A IA conversa e chama cálculos prontos; SQL livre só como reserva; cálculo sempre auditável.",
      "why": "Perguntas amplas são as mais comuns e as que mais erram com SQL livre."
    },
    "0015": {
      "file": "0015-mapa-do-projeto.md",
      "title": "Mapa do projeto",
      "decision": "Um mapa visual do projeto, atualizado em todo PR e checado no CI.",
      "why": "Os agentes executam com autonomia; o humano mantém a visão macro sem aprovar cada passo."
    }
  }
};
