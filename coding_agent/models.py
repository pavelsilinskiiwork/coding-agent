"""The Anthropic tool-use adapter. The agent never sees the SDK: it sees `Model.next`."""

from __future__ import annotations

import os

from .agent import ModelError, Step, ToolCall, Turn


def to_messages(task: str, history: list[Step]) -> list[dict]:
    messages: list[dict] = [{"role": "user", "content": task}]
    for step in history:
        content: list[dict] = []
        if step.text:
            content.append({"type": "text", "text": step.text})
        content += [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.input} for c in step.calls]
        messages.append({"role": "assistant", "content": content})
        if step.results:
            messages.append(
                {
                    "role": "user",
                    "content": [
                        {"type": "tool_result", "tool_use_id": r.id, "content": r.content, "is_error": r.is_error}
                        for r in step.results
                    ],
                }
            )
    return messages


class AnthropicModel:
    name = "anthropic"

    def __init__(self, model: str | None = None, client=None, max_tokens: int = 2000):
        self.model = model or os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
        self.max_tokens = max_tokens
        self._client = client

    @property
    def client(self):
        if self._client is None:
            from anthropic import Anthropic

            self._client = Anthropic()
        return self._client

    def next(self, system: str, task: str, history: list[Step], tools: list[dict]) -> Turn:
        if self._client is None and not os.getenv("ANTHROPIC_API_KEY"):
            raise ModelError("anthropic: ANTHROPIC_API_KEY is not set")
        try:
            response = self.client.messages.create(
                model=self.model, max_tokens=self.max_tokens, system=system, tools=tools, messages=to_messages(task, history)
            )
        except Exception as e:  # SDK errors differ by version; keep only the class name and the status
            status = getattr(e, "status_code", None)
            raise ModelError(f"anthropic: {e.__class__.__name__}" + (f" (HTTP {status})" if status else "")) from e
        text, calls = [], []
        for block in response.content:
            kind = getattr(block, "type", "")
            if kind == "text":
                text.append(block.text)
            elif kind == "tool_use":
                calls.append(ToolCall(block.id, block.name, dict(block.input or {})))
        usage = getattr(response, "usage", None)
        return Turn(
            "".join(text), calls, int(getattr(usage, "input_tokens", 0) or 0), int(getattr(usage, "output_tokens", 0) or 0)
        )
