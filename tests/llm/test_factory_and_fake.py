import pytest

from lumen.llm.factory import ConfigurationError, build_provider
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
