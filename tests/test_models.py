from types import SimpleNamespace

import pytest

from coding_agent.agent import ModelError, Step, ToolCall, ToolResult
from coding_agent.models import AnthropicModel, to_messages


class FakeClient:
    def __init__(self, content=None, error=None):
        self.content, self.error, self.kwargs = content or [], error, None
        self.messages = SimpleNamespace(create=self.create)

    def create(self, **kwargs):
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return SimpleNamespace(content=self.content, usage=SimpleNamespace(input_tokens=11, output_tokens=7))


def test_history_becomes_alternating_messages():
    history = [Step("thinking", [ToolCall("t1", "read_file", {"path": "m.py"})], [ToolResult("t1", "x = 1", False)])]
    m = to_messages("fix it", history)
    assert [x["role"] for x in m] == ["user", "assistant", "user"]
    assert m[1]["content"][1] == {"type": "tool_use", "id": "t1", "name": "read_file", "input": {"path": "m.py"}}
    assert m[2]["content"][0]["tool_use_id"] == "t1"


def test_response_blocks_become_a_turn():
    blocks = [SimpleNamespace(type="text", text="ok"), SimpleNamespace(type="tool_use", id="a", name="list_files", input={})]
    client = FakeClient(blocks)
    turn = AnthropicModel("some-model", client=client).next("sys", "task", [], [{"name": "list_files"}])
    assert turn.text == "ok" and turn.calls == [ToolCall("a", "list_files", {})]
    assert (turn.input_tokens, turn.output_tokens) == (11, 7)
    assert client.kwargs["model"] == "some-model" and client.kwargs["system"] == "sys"


def test_sdk_errors_keep_only_class_and_status():
    class Boom(Exception):
        status_code = 429

    with pytest.raises(ModelError) as e:
        AnthropicModel(client=FakeClient(error=Boom("secret detail sk-123"))).next("s", "t", [], [])
    assert str(e.value) == "anthropic: Boom (HTTP 429)" and "sk-123" not in str(e.value)


def test_missing_key_is_a_model_error(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ModelError, match="API_KEY"):
        AnthropicModel().next("s", "t", [], [])
