import pytest

from lumen.llm.factory import ConfigurationError, build_hybrid, build_provider
from lumen.llm.fake import FakeLLMProvider
from lumen.llm.provider import LLMError


def test_factory_builds_gemini_from_env() -> None:
    provider = build_provider({"GEMINI_API_KEY": "k", "GEMINI_MODEL": "m"})
    assert provider.name == "gemini:m"


@pytest.mark.parametrize(
    ("env", "message"),
    [
        ({"GEMINI_MODEL": "m"}, "GEMINI_API_KEY"),
        ({"GEMINI_API_KEY": "k"}, "GEMINI_MODEL"),
        ({"LUMEN_LLM_PROVIDER": "other"}, "Unknown LUMEN_LLM_PROVIDER"),
    ],
)
def test_factory_rejects_incomplete_configuration(env: dict[str, str], message: str) -> None:
    with pytest.raises(ConfigurationError, match=message):
        build_provider(env)


def test_fake_provider_is_deterministic_and_records_calls() -> None:
    fake = FakeLLMProvider(responses=["a", "b"])

    assert [fake.complete("s", "u1"), fake.complete("s", "u2")] == ["a", "b"]
    assert fake.calls == [("s", "u1"), ("s", "u2")]
    with pytest.raises(LLMError):
        fake.complete("s", "u3")


def test_hybrid_is_built_only_when_selected() -> None:
    assert build_hybrid({"LUMEN_LLM_PROVIDER": "gemini"}) is None

    without_key = build_hybrid({"LUMEN_LLM_PROVIDER": "hybrid"})
    assert without_key is not None
    assert without_key.real is None
    assert without_key.offline.name == "offline"
    assert without_key.free_questions == 5
    assert without_key.daily_free_questions == 100

    with_key = build_hybrid(
        {
            "LUMEN_LLM_PROVIDER": "hybrid",
            "GEMINI_API_KEY": "k",
            "GEMINI_MODEL": "m",
            "LUMEN_LLM_CACHE": "0",
            "LUMEN_DEMO_FREE_QUESTIONS": "2",
            "LUMEN_DEMO_DAILY_FREE_QUESTIONS": "30",
        }
    )
    assert with_key is not None
    assert with_key.real is not None
    assert with_key.real.name == "gemini:m"
    assert with_key.free_questions == 2
    assert with_key.daily_free_questions == 30


def test_hybrid_rejects_invalid_limit() -> None:
    with pytest.raises(ConfigurationError, match="LUMEN_DEMO_FREE_QUESTIONS"):
        build_hybrid({"LUMEN_LLM_PROVIDER": "hybrid", "LUMEN_DEMO_FREE_QUESTIONS": "muitas"})


def test_hybrid_rejects_invalid_daily_limit() -> None:
    with pytest.raises(ConfigurationError, match="LUMEN_DEMO_DAILY_FREE_QUESTIONS"):
        build_hybrid({"LUMEN_LLM_PROVIDER": "hybrid", "LUMEN_DEMO_DAILY_FREE_QUESTIONS": "-1"})
