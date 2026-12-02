"""Build the configured provider from environment variables (see `.env.example`)."""

import os
from collections.abc import Mapping

from lumen.llm.gemini import GeminiProvider
from lumen.llm.provider import LLMProvider


class ConfigurationError(Exception):
    """Missing or invalid LLM configuration."""


def build_provider(env: Mapping[str, str] | None = None) -> LLMProvider:
    env = os.environ if env is None else env
    provider = env.get("LUMEN_LLM_PROVIDER", "gemini")
    if provider == "gemini":
        return GeminiProvider(
            api_key=_required(env, "GEMINI_API_KEY"), model=_required(env, "GEMINI_MODEL")
        )
    raise ConfigurationError(f"Unknown LUMEN_LLM_PROVIDER: {provider!r} (supported: gemini)")


def _required(env: Mapping[str, str], key: str) -> str:
    value = env.get(key, "").strip()
    if not value:
        raise ConfigurationError(f"{key} is not set; see .env.example")
    return value
