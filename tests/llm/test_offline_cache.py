"""Offline replay, recording and response cache: no network, files in tmp_path."""

import socket
from pathlib import Path
from typing import Any

import pytest

from lumen.llm.cache import CachingProvider
from lumen.llm.factory import build_provider
from lumen.llm.fake import FakeLLMProvider
from lumen.llm.offline import OfflineProvider, RecordingProvider
from lumen.llm.provider import LLMError
from lumen.llm.store import ResponseStore


@pytest.fixture
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket.socket, "connect", refuse)


def test_recorded_questions_replay_offline_without_network(
    tmp_path: Path, no_network: None
) -> None:
    recordings = tmp_path / "llm.json"
    real = FakeLLMProvider(responses=["SELECT 1", "SELECT 2"])
    recorder = RecordingProvider(real, ResponseStore(recordings))
    recorder.complete("sys", "pergunta 1")
    recorder.complete("sys", "pergunta 2")

    offline = build_provider(
        {"LUMEN_LLM_PROVIDER": "offline", "LUMEN_LLM_RECORDINGS": str(recordings)}
    )

    assert offline.name == "offline"
    assert offline.complete("sys", "pergunta 1") == "SELECT 1"
    assert offline.complete("sys", "pergunta 2") == "SELECT 2"


def test_offline_unrecorded_question_is_an_llm_error(tmp_path: Path) -> None:
    offline = OfflineProvider(ResponseStore(tmp_path / "missing.json"))

    with pytest.raises(LLMError, match="não há resposta gravada"):
        offline.complete("sys", "nunca gravada")


def test_cache_avoids_second_call_for_same_question(tmp_path: Path) -> None:
    real = FakeLLMProvider(responses=["SELECT 1"])
    cached = CachingProvider(real, ResponseStore(tmp_path / "cache.json"))

    assert cached.complete("sys", "q") == "SELECT 1"
    assert cached.complete("sys", "q") == "SELECT 1"
    assert len(real.calls) == 1


def test_cache_persists_across_instances_and_separates_providers(tmp_path: Path) -> None:
    path = tmp_path / "cache.json"
    CachingProvider(FakeLLMProvider(responses=["A"]), ResponseStore(path)).complete("s", "q")

    again = FakeLLMProvider(responses=[])
    assert CachingProvider(again, ResponseStore(path)).complete("s", "q") == "A"
    assert again.calls == []

    class Other(FakeLLMProvider):
        @property
        def name(self) -> str:
            return "other"

    other = Other(responses=["B"])
    assert CachingProvider(other, ResponseStore(path)).complete("s", "q") == "B"


def test_factory_wraps_real_provider_with_cache_and_recording(tmp_path: Path) -> None:
    env = {
        "GEMINI_API_KEY": "k",
        "GEMINI_MODEL": "m",
        "LUMEN_LLM_RECORD": "1",
        "LUMEN_LLM_RECORDINGS": str(tmp_path / "rec.json"),
        "LUMEN_LLM_CACHE_PATH": str(tmp_path / "cache.json"),
    }
    provider = build_provider(env)

    assert isinstance(provider, RecordingProvider)
    assert provider.name == "gemini:m"
    assert not isinstance(
        build_provider({**env, "LUMEN_LLM_CACHE": "0", "LUMEN_LLM_RECORD": "0"}), CachingProvider
    )
