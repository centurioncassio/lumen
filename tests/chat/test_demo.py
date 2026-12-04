"""Hybrid demo chat (ADR-0013): recordings first, real provider within a per-session limit."""

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest

from lumen.chat.assistant import ChatAssistant, ReplyStatus
from lumen.chat.demo import HybridChat
from lumen.chat.quota import DailyQuota
from lumen.llm.conversation import AssistantTurn, Message
from lumen.llm.fake import FakeLLMProvider
from lumen.llm.offline import OfflineProvider, RecordingProvider
from lumen.llm.store import ResponseStore
from lumen.settings import open_readonly

EXAMPLE = "Quantos vendedores existem?"
RECORDED_ANSWER = "A amostra tem vendedores cadastrados."


@pytest.fixture
def connection(sample_marts_db: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    with open_readonly(sample_marts_db) as conn:
        yield conn


@pytest.fixture
def offline(tmp_path: Path, connection: duckdb.DuckDBPyConnection) -> OfflineProvider:
    """Recordings holding EXAMPLE as the first question of a conversation."""
    store = ResponseStore(tmp_path / "llm.json")
    recorder = RecordingProvider(
        FakeLLMProvider(turns=[AssistantTurn(text=RECORDED_ANSWER)]), store
    )
    ChatAssistant(recorder, connection).respond([], EXAMPLE)
    return OfflineProvider(store)


def _chat(
    connection: duckdb.DuckDBPyConnection,
    offline: OfflineProvider,
    real: FakeLLMProvider | None,
    free_questions: int = 2,
    quota: DailyQuota | None = None,
) -> HybridChat:
    daily = DailyQuota(100) if quota is None else quota
    return HybridChat(connection, offline, real, free_questions, [EXAMPLE], daily)


def test_recorded_question_does_not_call_the_real_provider(
    connection: duckdb.DuckDBPyConnection, offline: OfflineProvider
) -> None:
    real = FakeLLMProvider()

    result = _chat(connection, offline, real).respond([], EXAMPLE, free_used=99)

    assert result.reply.status is ReplyStatus.ANSWERED
    assert result.reply.text == RECORDED_ANSWER
    assert not result.used_free_question
    assert real.conversations == []


def test_free_question_calls_the_real_provider(
    connection: duckdb.DuckDBPyConnection, offline: OfflineProvider
) -> None:
    real = FakeLLMProvider(turns=[AssistantTurn(text="Olá! Posso ajudar com os dados.")])

    result = _chat(connection, offline, real).respond([], "Oi, tudo bem?", free_used=1)

    assert result.reply.status is ReplyStatus.ANSWERED
    assert result.used_free_question
    assert len(real.conversations) == 1


def test_above_the_limit_refuses_without_calling(
    connection: duckdb.DuckDBPyConnection, offline: OfflineProvider
) -> None:
    real = FakeLLMProvider(turns=[AssistantTurn(text="não deveria aparecer")])

    result = _chat(connection, offline, real, free_questions=2).respond(
        [], "Oi, tudo bem?", free_used=2
    )

    assert result.reply.status is ReplyStatus.FAILED
    assert "2 perguntas livres" in result.reply.text
    assert EXAMPLE in result.reply.text
    assert not result.used_free_question
    assert real.conversations == []


def test_without_real_provider_says_ai_is_unavailable(
    connection: duckdb.DuckDBPyConnection, offline: OfflineProvider
) -> None:
    result = _chat(connection, offline, None).respond([], "Oi, tudo bem?", free_used=0)

    assert result.reply.status is ReplyStatus.FAILED
    assert "não está disponível" in result.reply.text
    assert result.reply.history == [Message.user("Oi, tudo bem?")]


def test_example_after_other_questions_still_uses_recordings(
    connection: duckdb.DuckDBPyConnection, offline: OfflineProvider
) -> None:
    real = FakeLLMProvider()
    earlier = [Message.user("Oi"), Message.assistant("Olá!")]

    result = _chat(connection, offline, real).respond(earlier, EXAMPLE, free_used=0)

    assert result.reply.text == RECORDED_ANSWER
    assert real.conversations == []
    assert result.reply.history[:2] == earlier
    assert result.reply.history[2] == Message.user(EXAMPLE)
    assert result.reply.history[-1].text == RECORDED_ANSWER


def test_daily_limit_refuses_without_calling_once_exhausted(
    connection: duckdb.DuckDBPyConnection, offline: OfflineProvider
) -> None:
    real = FakeLLMProvider(turns=[AssistantTurn(text="Olá!"), AssistantTurn(text="Oi!")])
    chat = _chat(connection, offline, real, free_questions=10, quota=DailyQuota(2))

    first = chat.respond([], "Oi", free_used=0)
    second = chat.respond([], "Tudo bem?", free_used=0)
    third = chat.respond([], "E aí?", free_used=0)

    assert first.used_free_question
    assert second.used_free_question
    assert third.reply.status is ReplyStatus.FAILED
    assert "limite diário" in third.reply.text
    assert EXAMPLE in third.reply.text
    assert not third.used_free_question
    assert len(real.conversations) == 2


def test_recorded_question_does_not_consume_the_daily_limit(
    connection: duckdb.DuckDBPyConnection, offline: OfflineProvider
) -> None:
    real = FakeLLMProvider(turns=[AssistantTurn(text="Olá!")])
    chat = _chat(connection, offline, real, quota=DailyQuota(1))

    chat.respond([], EXAMPLE, free_used=0)
    result = chat.respond([], "Oi", free_used=0)

    assert result.used_free_question
    assert len(real.conversations) == 1
