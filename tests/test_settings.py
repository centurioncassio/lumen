"""Streamlit Cloud secrets become environment variables without overriding local ones."""

from lumen.settings import export_secrets


def test_string_secrets_fill_missing_env_vars_only() -> None:
    env = {"GEMINI_MODEL": "local-model"}
    secrets: dict[str, object] = {
        "LUMEN_LLM_PROVIDER": "hybrid",
        "GEMINI_MODEL": "cloud-model",
        "section": {"nested": "ignored"},
    }

    export_secrets(secrets, env)

    assert env == {"GEMINI_MODEL": "local-model", "LUMEN_LLM_PROVIDER": "hybrid"}
