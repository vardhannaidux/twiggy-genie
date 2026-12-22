"""Groq, the backup from another provider, for when every Gemini model is out of quota.

Its free limits are small: per model about 100 calls a day, and 8,000 tokens a minute, which is
one or two chat messages. So it is only used last, and a short wait is better than giving up.
"""

import asyncio
import json
import logging
from collections.abc import AsyncIterator, Sequence
from typing import Any

import httpx2

from genie_agent.llm.base import (
    AssistantMessage,
    Message,
    ModelUnavailableError,
    Prompt,
    Reply,
    Restart,
    TextDelta,
    ToolCall,
    ToolMessage,
    Usage,
    UserMessage,
)

logger = logging.getLogger(__name__)

_URL = "https://api.groq.com/openai/v1/chat/completions"
# Counted against the limit of tokens per minute before the answer starts, so kept small.
_MAX_ANSWER_TOKENS = 1500
_LONGEST_WAIT_SECONDS = 12


class _Limited(ValueError):
    """Out of quota. `wait` is how long until the next try can work."""

    def __init__(self, detail: str, wait: float) -> None:
        super().__init__(detail)
        self.wait = wait


class GroqModel:
    def __init__(
        self,
        api_key: str,
        models: Sequence[str],
        first_token_seconds: float,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._models = models
        self._first_token_seconds = first_token_seconds
        self._transport = transport

    async def stream(self, prompt: Prompt) -> AsyncIterator[TextDelta | Restart | Reply]:
        """Try each model, since each has its own quota. If all are used up, wait once if it is short."""
        for last_round in (False, True):
            waits = []
            for model in self._models:
                shown = False
                try:
                    async for event in self._stream_one(model, prompt):
                        shown = True
                        yield event
                    return
                except (httpx2.HTTPError, TimeoutError, OSError, ValueError) as error:
                    # ValueError covers an answer or tool call that is not valid JSON.
                    logger.warning("Model %s failed: %s %s", model, type(error).__name__, error)
                    if isinstance(error, _Limited):
                        waits.append(error.wait)
                if shown:
                    yield Restart()
            if last_round or not waits or min(waits) > _LONGEST_WAIT_SECONDS:
                break
            await asyncio.sleep(min(waits))
        raise ModelUnavailableError

    async def _stream_one(self, model: str, prompt: Prompt) -> AsyncIterator[TextDelta | Reply]:
        message = AssistantMessage(model=model)
        usage = Usage(model=model)
        # Tool calls arrive in pieces, each naming the call it belongs to.
        calls: dict[int, dict[str, str]] = {}
        finished = False
        async with (
            asyncio.timeout(self._first_token_seconds) as patience,
            httpx2.AsyncClient(headers=self._headers, timeout=30, transport=self._transport) as http,
            http.stream("POST", _URL, json=_body(model, prompt)) as response,
        ):
            if response.status_code != 200:
                detail = (await response.aread()).decode(errors="replace")[:300]
                if response.status_code == 429:
                    raise _Limited(f"HTTP 429: {detail}", _seconds(response.headers.get("retry-after")))
                raise ValueError(f"HTTP {response.status_code}: {detail}")
            async for line in response.aiter_lines():
                patience.reschedule(asyncio.get_running_loop().time() + self._first_token_seconds)
                if not line.startswith("data:"):
                    continue
                data = line.removeprefix("data:").strip()
                if data == "[DONE]":
                    finished = True
                    break
                chunk = json.loads(data)
                if "error" in chunk:
                    raise ValueError(str(chunk["error"])[:300])
                if counts := chunk.get("usage"):
                    usage.input_tokens = counts.get("prompt_tokens", 0)
                    usage.output_tokens = counts.get("completion_tokens", 0)
                for choice in chunk.get("choices", []):
                    delta = choice["delta"]
                    if text := delta.get("content"):
                        message.text += text
                        yield TextDelta(text)
                    for piece in delta.get("tool_calls") or []:
                        call = calls.setdefault(piece["index"], {"id": "", "name": "", "arguments": ""})
                        call["id"] += piece.get("id") or ""
                        call["name"] += piece.get("function", {}).get("name") or ""
                        call["arguments"] += piece.get("function", {}).get("arguments") or ""
                    if choice.get("finish_reason") == "length":
                        raise ValueError("the answer was cut off")
        if not finished:
            raise ValueError("the answer stopped early")
        # The gate and the MCP server check the arguments, exactly as for Gemini.
        message.tool_calls = [
            ToolCall(id=call["id"], name=call["name"], arguments=json.loads(call["arguments"] or "{}") or {})
            for _, call in sorted(calls.items())
        ]
        yield Reply(message, usage)


def _body(model: str, prompt: Prompt) -> dict[str, Any]:
    return {
        "model": model,
        "messages": [{"role": "system", "content": prompt.system}, *_messages(prompt.messages)],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in prompt.tools
        ],
        "temperature": 0.2,
        "reasoning_effort": "low",
        "max_completion_tokens": _MAX_ANSWER_TOKENS,
        "stream": True,
        "stream_options": {"include_usage": True},
    }


def _seconds(retry_after: str | None) -> float:
    try:
        return max(0.0, float(retry_after or ""))
    except ValueError:
        return float("inf")


def _messages(messages: Sequence[Message]) -> list[dict[str, Any]]:
    translated: list[dict[str, Any]] = []
    for message in messages:
        if isinstance(message, UserMessage):
            translated.append({"role": "user", "content": message.text})
        elif isinstance(message, ToolMessage):
            content = json.dumps(message.result, ensure_ascii=False)
            translated.append({"role": "tool", "tool_call_id": message.call_id, "content": content})
        else:
            entry: dict[str, Any] = {"role": "assistant", "content": message.text}
            if message.tool_calls:
                entry["tool_calls"] = [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                    }
                    for call in message.tool_calls
                ]
            translated.append(entry)
    return translated
