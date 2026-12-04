"""Chat page with a fake assistant provider: conversation, no SQL by default, history."""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import lumen.llm.factory as factory


@pytest.fixture
def app_env(sample_marts_db: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("LUMEN_DUCKDB_PATH", str(sample_marts_db))
    # The apps below replace factory functions in-process; restore them after each test.
    monkeypatch.setattr(factory, "build_provider", factory.build_provider)
    monkeypatch.setattr(factory, "build_hybrid", factory.build_hybrid)
    # The daily quota lives in st.cache_resource, shared by every AppTest of the process.
    st.cache_resource.clear()
    return sample_marts_db


@pytest.mark.usefixtures("app_env")
def test_conversation_shows_text_hides_sql_and_keeps_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def chat_with_fake() -> None:
        import streamlit as st

        import lumen.llm.factory as factory
        from lumen.dashboard.app import chat_page
        from lumen.llm.conversation import AssistantTurn, ToolCall
        from lumen.llm.fake import FakeLLMProvider

        if "fake" not in st.session_state:
            sql = "SELECT count(*) AS vendedores FROM marts.dim_seller"
            st.session_state["fake"] = FakeLLMProvider(
                turns=[
                    AssistantTurn(tool_calls=(ToolCall("consultar_sql", {"sql": sql}),)),
                    AssistantTurn(text="Olá! A loja tem 3 vendedores na amostra."),
                    AssistantTurn(text="Claro, posso detalhar."),
                ]
            )
        factory.build_provider = lambda env=None: st.session_state["fake"]
        chat_page()

    app = AppTest.from_function(chat_with_fake).run(timeout=30)
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    app.chat_input[0].set_value("Quantos vendedores?").run(timeout=30)

    assert not app.exception
    texts = [m.value for m in app.markdown]
    assert any("vendedores na amostra" in t for t in texts)
    assert app.expander[0].label == "Ver como calculei"
    assert [c.value for c in app.code] == ["SELECT count(*) AS vendedores FROM marts.dim_seller"]

    app.chat_input[0].set_value("e em 2018?").run(timeout=30)

    fake = app.session_state["fake"]
    assert [m.text for m in fake.conversations[-1] if m.role == "user"] == [
        "Quantos vendedores?",
        "e em 2018?",
    ]
    assert len([m for m in app.chat_message]) == 4


def test_result_chart_line_with_dates_serializes() -> None:
    """Regression: an untyped x shorthand made Altair infer types from dict data and fail."""
    from datetime import date

    from lumen.dashboard.charts import result_chart
    from lumen.dashboard.theme import DARK

    chart = result_chart(
        "line", "Mês", "Receita", [date(2018, 1, 1), date(2018, 2, 1)], [1.0, 2.0], DARK
    )

    assert chart.to_dict()["encoding"]["x"]["type"] == "temporal"


@pytest.mark.usefixtures("app_env")
def test_hybrid_mode_counts_free_questions_per_session(tmp_path: Path) -> None:
    recordings = tmp_path / "llm.json"

    def hybrid_chat(recordings: str) -> None:
        import streamlit as st

        import lumen.llm.factory as factory
        from lumen.dashboard.app import chat_page
        from lumen.llm.conversation import AssistantTurn
        from lumen.llm.fake import FakeLLMProvider
        from lumen.llm.offline import OfflineProvider
        from lumen.llm.store import ResponseStore

        if "fake" not in st.session_state:
            st.session_state["fake"] = FakeLLMProvider(
                turns=[AssistantTurn(text="Olá! Posso ajudar com os dados.")]
            )
        from pathlib import Path

        offline = OfflineProvider(ResponseStore(Path(recordings)))
        factory.build_hybrid = lambda env=None: factory.HybridProviders(
            offline, st.session_state["fake"], 1, 100
        )
        chat_page()

    app = AppTest.from_function(hybrid_chat, args=(str(recordings),)).run(timeout=30)
    assert not app.exception, app.exception
    app.chat_input[0].set_value("Oi").run(timeout=30)
    app.chat_input[0].set_value("Tudo bem?").run(timeout=30)

    assert not app.exception, app.exception
    texts = [m.value for m in app.markdown]
    assert any("Posso ajudar" in t for t in texts)
    assert any("1 perguntas livres" in t for t in texts)
    assert len(app.session_state["fake"].conversations) == 1
    assert app.session_state["chat_free_used"] == 1


@pytest.mark.usefixtures("app_env")
def test_first_question_replaces_welcome_and_pins_the_answer_top() -> None:
    def chat_with_fake() -> None:
        import streamlit as st

        import lumen.llm.factory as factory
        from lumen.dashboard.app import chat_page
        from lumen.llm.conversation import AssistantTurn
        from lumen.llm.fake import FakeLLMProvider

        if "fake" not in st.session_state:
            st.session_state["fake"] = FakeLLMProvider(turns=[AssistantTurn(text="Resposta.")])
        factory.build_provider = lambda env=None: st.session_state["fake"]
        chat_page()

    def html_bodies(app: AppTest) -> list[str]:
        return [str(e.proto.body) for e in app.get("html")]

    app = AppTest.from_function(chat_with_fake).run(timeout=30)
    assert any("lm-hero-title" in b for b in html_bodies(app))
    app.chat_input(key="chat_input_welcome").set_value("Oi").run(timeout=30)

    assert not app.exception, app.exception
    assert not any("lm-hero-title" in b for b in html_bodies(app))
    assert len(app.chat_message) == 2
    assert sum("stChatMessageAvatarUser" in b for b in html_bodies(app)) == 1


@pytest.mark.usefixtures("app_env")
def test_suggestions_send_the_question_and_follow_ups_skip_the_one_asked() -> None:
    def chat_with_fake() -> None:
        import streamlit as st

        import lumen.llm.factory as factory
        from lumen.dashboard.app import chat_page
        from lumen.llm.conversation import AssistantTurn, ToolCall
        from lumen.llm.fake import FakeLLMProvider

        if "fake" not in st.session_state:
            st.session_state["fake"] = FakeLLMProvider(
                turns=[
                    AssistantTurn(tool_calls=(ToolCall("receita_por_estado", {}),)),
                    AssistantTurn(text="Veja os estados na amostra."),
                ]
            )
        factory.build_provider = lambda env=None: st.session_state["fake"]
        chat_page()

    app = AppTest.from_function(chat_with_fake).run(timeout=30)
    assert not app.exception, app.exception
    suggestion = app.button(key="suggestion_2")
    asked = suggestion.label
    suggestion.click().run(timeout=30)

    assert not app.exception, app.exception
    fake = app.session_state["fake"]
    assert [m.text for m in fake.conversations[0] if m.role == "user"] == [asked]
    assert any("estados na amostra" in m.value for m in app.markdown)
    follow_ups = [b.label for b in app.button if b.key and b.key.startswith("follow_up_")]
    assert follow_ups
    assert all("maior ticket" not in f for f in follow_ups)


def _hybrid_with_daily_limit(recordings: str) -> None:
    """Hybrid chat with plenty of per-session questions and a daily limit of one."""
    import streamlit as st

    import lumen.llm.factory as factory
    from lumen.dashboard.app import chat_page
    from lumen.llm.conversation import AssistantTurn
    from lumen.llm.fake import FakeLLMProvider
    from lumen.llm.offline import OfflineProvider
    from lumen.llm.store import ResponseStore

    if "fake" not in st.session_state:
        st.session_state["fake"] = FakeLLMProvider(turns=[AssistantTurn(text="Resposta livre.")])
    from pathlib import Path

    offline = OfflineProvider(ResponseStore(Path(recordings)))
    factory.build_hybrid = lambda env=None: factory.HybridProviders(
        offline, st.session_state["fake"], 5, 1
    )
    chat_page()


@pytest.mark.usefixtures("app_env")
def test_daily_limit_holds_across_sessions(tmp_path: Path) -> None:
    recordings = str(tmp_path / "llm.json")
    first = AppTest.from_function(_hybrid_with_daily_limit, args=(recordings,)).run(timeout=30)
    first.chat_input[0].set_value("Oi").run(timeout=30)
    assert not first.exception, first.exception
    assert len(first.session_state["fake"].conversations) == 1

    # A reload (F5) or a new tab is a new session: it must not get a fresh daily limit.
    second = AppTest.from_function(_hybrid_with_daily_limit, args=(recordings,)).run(timeout=30)
    second.chat_input[0].set_value("Tudo bem?").run(timeout=30)

    assert not second.exception, second.exception
    assert any("limite diário" in m.value for m in second.markdown)
    assert second.session_state["fake"].conversations == []
    assert second.session_state["chat_free_used"] == 0


@pytest.mark.usefixtures("app_env")
def test_chat_inputs_cap_the_question_length(tmp_path: Path) -> None:
    from lumen.dashboard.app import CHAT_MAX_CHARS

    app = AppTest.from_function(_hybrid_with_daily_limit, args=(str(tmp_path / "l.json"),))
    app.run(timeout=30)
    assert app.chat_input(key="chat_input_welcome").proto.max_chars == CHAT_MAX_CHARS
    app.chat_input[0].set_value("Oi").run(timeout=30)

    assert not app.exception, app.exception
    assert app.chat_input(key="chat_input").proto.max_chars == CHAT_MAX_CHARS
    assert CHAT_MAX_CHARS == 500
