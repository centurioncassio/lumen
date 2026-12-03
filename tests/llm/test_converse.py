"""Tool-calling conversation per provider, with stubs (no network)."""

import base64
import json
from pathlib import Path
from typing import Any, cast

from google import genai
from google.genai import types

from lumen.llm.cache import CachingProvider
from lumen.llm.conversation import AssistantTurn, Message, ToolCall, ToolSpec
from lumen.llm.fake import FakeLLMProvider
from lumen.llm.gemini import GeminiProvider
from lumen.llm.groq import GroqProvider
from lumen.llm.offline import OfflineProvider, RecordingProvider
from lumen.llm.store import ResponseStore

TOOLS = [ToolSpec("resumo", "Resumo", {"type": "object", "properties": {}})]
CALL = ToolCall(
    "resumo", {"inicio": "2017-01-01"}, id="c1", signature=base64.b64encode(b"sig").decode()
)
HISTORY = [
    Message.user("como estamos?"),
    Message.assistant("", (CALL,)),
    Message.tool(CALL, json.dumps({"receita": 10.5})),
]


class _GeminiModels:
    def __init__(self, response: types.GenerateContentResponse) -> None:
        self.response = response
        self.requests: list[dict[str, Any]] = []

    def generate_content(self, **kwargs: Any) -> types.GenerateContentResponse:
        self.requests.append(kwargs)
        return self.response


def _gemini(parts: list[types.Part]) -> tuple[GeminiProvider, _GeminiModels]:
    response = types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=parts))]
    )
    models = _GeminiModels(response)
    client = cast(genai.Client, type("C", (), {"models": models})())
    return GeminiProvider("k", "m", client=client), models


def test_gemini_sends_history_tools_and_signature_and_parses_calls() -> None:
    provider, models = _gemini(
        [
            types.Part(
                function_call=types.FunctionCall(id="c2", name="resumo", args={"fim": "2018"}),
                thought_signature=b"s2",
            )
        ]
    )

    turn = provider.converse("sys", HISTORY, TOOLS)

    assert turn.tool_calls == (
        ToolCall("resumo", {"fim": "2018"}, id="c2", signature=base64.b64encode(b"s2").decode()),
    )
    request = models.requests[0]
    contents: list[types.Content] = request["contents"]
    assert [c.role for c in contents] == ["user", "model", "user"]
    model_part = contents[1].parts[0]  # type: ignore[index]  # SDK fields are Optional; set by this request
    assert model_part.function_call.name == "resumo"  # type: ignore[union-attr]  # SDK fields are Optional; set by this request
    assert model_part.thought_signature == b"sig"
    tool_part = contents[2].parts[0]  # type: ignore[index]  # SDK fields are Optional; set by this request
    assert tool_part.function_response.response == {"result": {"receita": 10.5}}  # type: ignore[union-attr]  # SDK fields are Optional; set by this request
    config: types.GenerateContentConfig = request["config"]
    assert config.automatic_function_calling.disable is True  # type: ignore[union-attr]  # SDK fields are Optional; set by this request
    assert config.tools[0].function_declarations[0].name == "resumo"  # type: ignore[index,union-attr]  # SDK fields are Optional; set by this request


def test_gemini_text_turn_skips_thoughts() -> None:
    provider, _ = _gemini([types.Part(text="pensando", thought=True), types.Part(text="Oi!")])

    assert provider.converse("sys", [Message.user("oi")], TOOLS) == AssistantTurn(text="Oi!")


def test_groq_maps_tool_messages_and_parses_calls() -> None:
    requests: list[dict[str, Any]] = []

    def transport(url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
        requests.append(body)
        call = {"id": "c9", "function": {"name": "resumo", "arguments": '{"fim": "2018"}'}}
        return {"choices": [{"message": {"content": None, "tool_calls": [call]}}]}

    turn = GroqProvider("k", "m", transport=transport).converse("sys", HISTORY, TOOLS)

    assert turn.tool_calls == (ToolCall("resumo", {"fim": "2018"}, id="c9"),)
    sent = requests[0]["messages"]
    assert [m["role"] for m in sent] == ["system", "user", "assistant", "tool"]
    assert sent[2]["tool_calls"][0]["id"] == "c1" and sent[3]["tool_call_id"] == "c1"
    assert requests[0]["tools"][0]["function"]["name"] == "resumo"


def test_record_then_replay_offline_and_cache(tmp_path: Path) -> None:
    turn = AssistantTurn(text="Oi!", tool_calls=(CALL,))
    recordings = ResponseStore(tmp_path / "rec.json")
    RecordingProvider(FakeLLMProvider(turns=[turn]), recordings).converse("s", HISTORY, TOOLS)

    replay = OfflineProvider(ResponseStore(tmp_path / "rec.json")).converse("s", HISTORY, TOOLS)
    assert replay == turn

    inner = FakeLLMProvider(turns=[turn])
    cached = CachingProvider(inner, ResponseStore(tmp_path / "cache.json"))
    assert cached.converse("s", HISTORY, TOOLS) == cached.converse("s", HISTORY, TOOLS) == turn
    assert len(inner.conversations) == 1
