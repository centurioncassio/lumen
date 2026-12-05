# Decisões de arquitetura (ADRs)

Formato: [0000-template.md](0000-template.md). Cada ADR nasce de uma issue `type:decision`.

| ADR | Decisão | Status |
|---|---|---|
| [0001](0001-processo-de-engenharia.md) | Processo de engenharia enxuto (Issues + Projects, fatia vertical) | Aceito |
| [0002](0002-fluxo-git.md) | Fluxo Git: um PR por issue, merge squash | Aceito (merge: ver ADR-0012) |
| [0003](0003-stack-base.md) | Stack base: Python 3.13+, uv, ruff, mypy strict, pytest, pre-commit; código em inglês | Aceito |
| [0004](0004-armazenamento-e-transformacao.md) | DuckDB + dbt (dbt-duckdb) | Aceito |
| [0005](0005-interface.md) | Interface em Streamlit | Aceito |
| [0006](0006-integracao-llm.md) | LLM: Gemini/Groq gratuitos, `LLMProvider`, modo offline | Aceito |
| [0007](0007-seguranca-chat-sql.md) | Segurança do chat: read-only, só SELECT, limites, sem número inventado | Aceito |
| [0008](0008-escopo-ciencia-de-dados.md) | Ciência de dados: atraso → nota de review | Aceito |
| [0009](0009-deploy.md) | Deploy no Streamlit Community Cloud, marts via GitHub Release | Aceito |
| [0010](0010-definicao-de-receita.md) | Receita = itens + frete, exceto cancelados/indisponíveis | Aceito |
| [0011](0011-definicao-dos-kpis.md) | KPIs do dashboard: regra da receita para tudo; a nota inclui cancelados | Aceito |
| [0012](0012-merge-autonomo-com-revisor.md) | Merge pelo agente com CI verde, revisor independente e gatilhos de exceção | Aceito |
| [0013](0013-llm-na-demo-publica.md) | Demo pública: LLM híbrido (offline + chave com limite por sessão) | Aceito |
| [0014](0014-chat-conversacional.md) | Chat conversacional: ferramentas de KPI, SQL livre como reserva, cálculo auditável e recolhido | Aceito |
| [0015](0015-mapa-do-projeto.md) | Mapa visual do projeto, atualizado em todo PR e checado no CI | Aceito |
