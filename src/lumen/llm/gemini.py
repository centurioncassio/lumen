"""Google Gemini provider (free tier). Check current limits on the provider site."""

from google import genai
from google.genai import errors, types

from lumen.llm.provider import LLMError, RateLimitError
from lumen.llm.retry import with_backoff

_HTTP_TOO_MANY_REQUESTS = 429


class GeminiProvider:
    def __init__(self, api_key: str, model: str, client: genai.Client | None = None) -> None:
        self._model = model
        self._client = client if client is not None else genai.Client(api_key=api_key)

    @property
    def name(self) -> str:
        return f"gemini:{self._model}"

    def complete(self, system: str, user: str) -> str:
        return with_backoff(lambda: self._complete_once(system, user))

    def _complete_once(self, system: str, user: str) -> str:
        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=user,
                config=types.GenerateContentConfig(system_instruction=system, temperature=0.0),
            )
        except errors.APIError as error:
            if error.code == _HTTP_TOO_MANY_REQUESTS:
                raise RateLimitError(str(error)) from error
            raise LLMError(str(error)) from error
        if not response.text:
            raise LLMError("Gemini returned an empty response")
        return response.text
