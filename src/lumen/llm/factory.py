"""Build the configured provider from environment variables (see `.env.example`)."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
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

    LUMEN_LLM_PROVIDER=hybrid is built by `build_hybrid`.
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
        cache = ResponseStore(
            Path(env.get("LUMEN_LLM_CACHE_PATH", DEFAULT_CACHE)), discard_corrupt=True
        )
        real = CachingProvider(real, cache)
    if env.get("LUMEN_LLM_RECORD") == "1":
        real = RecordingProvider(real, ResponseStore(recordings_path))
    return real


def _required(env: Mapping[str, str], key: str) -> str:
    value = env.get(key, "").strip()
    if not value:
        raise ConfigurationError(f"{key} is not set; see .env.example")
    return value


DEFAULT_FREE_QUESTIONS = 5
# Premise, not a measurement: 100 free questions a day, each up to 7 Gemini calls.
DEFAULT_DAILY_FREE_QUESTIONS = 100


@dataclass(frozen=True)
class HybridProviders:
    """Providers for the public demo's hybrid mode (ADR-0013)."""

    offline: LLMProvider
    # None when GEMINI_API_KEY/GEMINI_MODEL are not set: only recorded questions work.
    real: LLMProvider | None
    free_questions: int
    # Free questions per UTC day, shared by every session of the process.
    daily_free_questions: int


def build_hybrid(env: Mapping[str, str] | None = None) -> HybridProviders | None:
    """With LUMEN_LLM_PROVIDER=hybrid, the recordings plus Gemini and the per-session limit
    of free questions (LUMEN_DEMO_FREE_QUESTIONS) and the daily limit for the whole process
    (LUMEN_DEMO_DAILY_FREE_QUESTIONS); otherwise None."""
    env = os.environ if env is None else env
    if env.get("LUMEN_LLM_PROVIDER") != "hybrid":
        return None
    free_questions = _non_negative(env, "LUMEN_DEMO_FREE_QUESTIONS", DEFAULT_FREE_QUESTIONS)
    daily = _non_negative(env, "LUMEN_DEMO_DAILY_FREE_QUESTIONS", DEFAULT_DAILY_FREE_QUESTIONS)
    recordings = ResponseStore(Path(env.get("LUMEN_LLM_RECORDINGS", DEFAULT_RECORDINGS)))
    try:
        real: LLMProvider | None = build_provider({**env, "LUMEN_LLM_PROVIDER": "gemini"})
    except ConfigurationError:
        real = None
    return HybridProviders(OfflineProvider(recordings), real, free_questions, daily)


def _non_negative(env: Mapping[str, str], key: str, default: int) -> int:
    raw = env.get(key, "").strip() or str(default)
    if not raw.isdigit():
        raise ConfigurationError(f"{key} must be a non-negative integer, got {raw!r}")
    return int(raw)
