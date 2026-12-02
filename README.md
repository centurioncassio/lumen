# Lumen — Plataforma de Dados + BI com Chat em SQL

> Respostas sobre vendas, frete e satisfação em segundos, sem depender de alguém técnico.

[![CI](https://github.com/centurioncassio/lumen/actions/workflows/ci.yml/badge.svg)](https://github.com/centurioncassio/lumen/actions/workflows/ci.yml)

**Status:** 🚧 M0 — Fundação (planejamento). Acompanhe em [Issues](../../issues) e [Milestones](../../milestones).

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
Olist Brazilian E-Commerce Public Dataset (Kaggle). Licença e citação: a confirmar no M1.

## Desenvolvimento
Pré-requisito: [uv](https://docs.astral.sh/uv/).
```bash
uv sync                          # cria o ambiente e instala as dependências
uv run pre-commit install        # ativa os checks antes de cada commit
uv run pytest                    # roda os testes
```
