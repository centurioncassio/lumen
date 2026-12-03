"""Build the configured provider from environment variables (see `.env.example`)."""

import os
from collections.abc import Mapping
from pathlib import Path

from lumen.llm.cache import CachingProvider
from lumen.llm.gemini import GeminiProvider
from lumen.llm.groq import GroqProvider
from lumen.llm.offline import OfflineProvider, RecordingProvider
from lumen.llm.provider import LLMProvider
from lumen.llm.store import ResponseStore

DEFAULT_RECORDINGS = "recordings/llm.json"
DEFAULT_CACHE = "data/llm_cache.json"


class ConfigurationError(Exception):
    """Missing or invalid LLM configuration."""


def build_provider(env: Mapping[str, str] | None = None) -> LLMProvider:
    """Provider chosen by LUMEN_LLM_PROVIDER (gemini | groq | offline).

    Real providers are wrapped by the response cache (LUMEN_LLM_CACHE=0 disables it) and,
    with LUMEN_LLM_RECORD=1, record every completion (cached or not) for the offline mode.
    """
    env = os.environ if env is None else env
    provider = env.get("LUMEN_LLM_PROVIDER", "gemini")
    recordings_path = Path(env.get("LUMEN_LLM_RECORDINGS", DEFAULT_RECORDINGS))
    if provider == "offline":
        return OfflineProvider(ResponseStore(recordings_path))

    real: LLMProvider
    if provider == "gemini":
        real = GeminiProvider(
            api_key=_required(env, "GEMINI_API_KEY"), model=_required(env, "GEMINI_MODEL")
        )
    elif provider == "groq":
        real = GroqProvider(
            api_key=_required(env, "GROQ_API_KEY"), model=_required(env, "GROQ_MODEL")
        )
    else:
        raise ConfigurationError(
            f"Unknown LUMEN_LLM_PROVIDER: {provider!r} (supported: gemini, groq, offline)"
        )

    if env.get("LUMEN_LLM_CACHE", "1") != "0":
        cache = ResponseStore(Path(env.get("LUMEN_LLM_CACHE_PATH", DEFAULT_CACHE)))
        real = CachingProvider(real, cache)
    if env.get("LUMEN_LLM_RECORD") == "1":
        real = RecordingProvider(real, ResponseStore(recordings_path))
    return real


def _required(env: Mapping[str, str], key: str) -> str:
    value = env.get(key, "").strip()
    if not value:
        raise ConfigurationError(f"{key} is not set; see .env.example")
    return value
