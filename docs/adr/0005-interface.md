# ADR-0005 — Interface em Streamlit

- **Status:** Aceito
- **Data:** 2026-12-02
- **Decisor:** Responsável técnico
- **Issue:** #4

## Contexto
O gestor precisa de um dashboard de KPIs e de um chat. A ferramenta é interna e o tempo de entrega importa.

## Opções consideradas
| Opção | Prós | Contras |
|---|---|---|
| Streamlit | Python puro, gráficos e chat prontos, deploy gratuito | Visual padronizado, pouca liberdade de design |
| Next.js + API | Visual livre, demonstra full stack | O dobro de peças e de trabalho; o Aria já cobre full stack |

## Decisão
Streamlit para o dashboard e o chat, num único app.

## Por quê
- É o padrão para ferramenta interna de dados e permite entregar o M1 rápido.
- O full stack com frontend separado fica para o Aria, sem repetir esforço aqui.

## Consequências
- A interface só consome as camadas de domínio (consultas, chat). Lógica de negócio não vai para a UI, e isso a mantém testável e substituível.
- Facilita o deploy (ADR-0009).
