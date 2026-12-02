# ADR-0009 — Deploy da demo no Streamlit Community Cloud

- **Status:** Aceito
- **Data:** 2026-12-02
- **Decisor:** Responsável técnico
- **Issue:** #8

## Contexto
Quem avalia o projeto precisa abrir a demo pelo navegador, sem instalar nada e sem custo para o projeto.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| **Streamlit Community Cloud** | Nativo para Streamlit, gratuito, deploy automático a cada merge na `main` | Recursos limitados |
| Hugging Face Spaces | Gratuito, aceita Streamlit | Mais configuração |
| Render | Genérico | O app dorme quando ocioso e demora a acordar |

## Decisão
- Deploy no Streamlit Community Cloud a partir da `main`.
- **Dados na demo:** o banco DuckDB final (só os marts, já tratados) é publicado como asset de GitHub Release, e o app baixa esse arquivo ao iniciar, com checksum. Os dados brutos continuam fora do git e fora do deploy.
- A demo pública roda em modo offline do LLM (ADR-0006) ou com uma chave do plano gratuito com limite por visitante. A escolha fica para o M3.

## Consequências
- Um passo de release gera e publica o banco de marts.
- O README tem o link da demo e o selo de status.
