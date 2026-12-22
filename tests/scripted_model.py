"""Stands in for the AI, so tests are exact, free and can make it misbehave."""

import asyncio
from collections.abc import AsyncIterator
from typing import Any

from genie_agent.llm.base import (
    AssistantMessage,
    ModelUnavailableError,
    Prompt,
    Reply,
    TextDelta,
    ToolCall,
    ToolMessage,
    Usage,
)


def call(name: str, **arguments: Any) -> ToolCall:
    return ToolCall(id=f"call-{name}", name=name, arguments=arguments)


class ScriptedModel:
    def __init__(self) -> None:
        self.script: list[str | list[ToolCall] | Exception] = []
        self.prompts: list[Prompt] = []
        self.thinking_seconds = 0.0

    def will(self, *steps: str | list[ToolCall] | Exception) -> None:
        self.script, self.prompts = list(steps), []

    async def stream(self, prompt: Prompt) -> AsyncIterator[TextDelta | Reply]:
        self.prompts.append(prompt)
        await asyncio.sleep(self.thinking_seconds)
        step = self.script.pop(0) if self.script else ModelUnavailableError()
        if isinstance(step, Exception):
            raise step
        message = AssistantMessage(model="scripted")
        if isinstance(step, str):
            message.text = step
            yield TextDelta(step)
        else:
            message.tool_calls = step
        yield Reply(message, Usage("scripted", 10, 5))

    def results(self) -> list[dict[str, Any]]:
        """Tool results the AI has been shown, as of its last prompt."""
        return [m.result for m in self.prompts[-1].messages if isinstance(m, ToolMessage)]
