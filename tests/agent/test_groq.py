"""The backup provider: translation, broken answers, and when it takes over."""

import json
from collections.abc import AsyncIterator
from typing import Any

import anyio
import httpx2
import pytest
from genie_agent.llm.backup import WithBackup
from genie_agent.llm.base import (
    AssistantMessage,
    ModelUnavailableError,
    Prompt,
    Reply,
    Restart,
    TextDelta,
    ToolCall,
    ToolMessage,
    ToolSpec,
    Usage,
    UserMessage,
)
from genie_agent.llm.groq import GroqModel

HISTORY = [
    UserMessage(text="dosa"),
    AssistantMessage(tool_calls=[ToolCall(id="1", name="find", arguments={"q": "dosa"}, signature="x")]),
    ToolMessage(call_id="1", name="find", result={"price": "₹90"}),
]
PROMPT = Prompt("system", HISTORY, [ToolSpec("find", "Finds food", {"type": "object"})])


def delta(finish: str | None = None, **fields: Any) -> dict[str, Any]:
    return {"choices": [{"index": 0, "delta": fields, "finish_reason": finish}]}


def piece(index: int, arguments: str, **start: Any) -> dict[str, Any]:
    name = {"name": start.pop("name")} if start else {}
    return {"index": index, **start, "function": {**name, "arguments": arguments}}


def run(model: Any) -> list[Any]:
    events: list[Any] = []

    async def collect() -> None:
        try:
            async for event in model.stream(PROMPT):
                events.append(event)
        except ModelUnavailableError as error:
            events.append(error)

    anyio.run(collect)
    return events


def groq(chunks: list[Any], status: int = 200, done: bool = True) -> tuple[list[Any], dict[str, Any]]:
    sent: dict[str, Any] = {}

    def answer(request: httpx2.Request) -> httpx2.Response:
        sent.update(json.loads(request.content))
        lines = [f"data: {json.dumps(chunk)}\n\n" for chunk in chunks] + ["data: [DONE]\n\n"] * done
        return httpx2.Response(status, text="".join(lines))

    return run(GroqModel("key", ["m"], 5, httpx2.MockTransport(answer))), sent


def test_history_and_tool_calls_are_translated() -> None:
    chunks = [
        delta(tool_calls=[piece(0, '{"q": ', id="a", name="find")]),
        delta(tool_calls=[piece(0, '"idli"}'), piece(1, "", id="b", name="view_cart")]),
        {"choices": [], "usage": {"prompt_tokens": 7, "completion_tokens": 3}},
    ]
    [reply], sent = groq(chunks)
    assert [(c.id, c.name, c.arguments) for c in reply.message.tool_calls] == [
        ("a", "find", {"q": "idli"}),
        ("b", "view_cart", {}),
    ]
    assert reply.usage == Usage("m", 7, 3)
    assert [m["role"] for m in sent["messages"]] == ["system", "user", "assistant", "tool"]
    assert sent["messages"][2]["tool_calls"][0]["id"] == sent["messages"][3]["tool_call_id"] == "1"
    assert "signature" not in json.dumps(sent), "Gemini's private data stays with Gemini"
    assert sent["tools"][0]["function"]["name"] == "find"


@pytest.mark.parametrize("status", [400, 401, 413, 429, 500])
def test_an_error_means_unavailable(status: int) -> None:
    events, _ = groq([], status)
    assert [type(e) for e in events] == [ModelUnavailableError]


@pytest.mark.parametrize(
    ("chunks", "done"),
    [
        ([delta(content="Wh")], False),
        ([delta(content="Wh"), {"error": {"message": "no"}}], True),
        ([delta(content="Wh"), delta(finish="length")], True),
        ([delta(content="Wh"), delta(tool_calls=[piece(0, '{"q', id="a", name="find")])], True),
    ],
)
def test_a_broken_answer_is_withdrawn(chunks: list[Any], done: bool) -> None:
    events, _ = groq(chunks, done=done)
    assert events[:2] == [TextDelta("Wh"), Restart()]
    assert isinstance(events[2], ModelUnavailableError)
    assert len(events) == 3


@pytest.mark.parametrize(
    ("wait", "answers", "asked"),
    [("0", 1, ["m1", "m2", "m1"]), ("600", 0, ["m1", "m2"]), (None, 0, ["m1", "m2"])],
)
def test_a_short_wait_is_worth_it_and_a_long_one_is_not(
    wait: str | None, answers: int, asked: list[str]
) -> None:
    seen: list[str] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(json.loads(request.content)["model"])
        if len(seen) <= 2:
            return httpx2.Response(429, headers={"retry-after": wait} if wait else {})
        return httpx2.Response(200, text=f"data: {json.dumps(delta(content='hi'))}\n\ndata: [DONE]\n\n")

    events = run(GroqModel("key", ["m1", "m2"], 5, httpx2.MockTransport(answer)))
    assert seen == asked
    assert sum(isinstance(e, Reply) for e in events) == answers


class Fake:
    def __init__(self, name: str, works: bool) -> None:
        self.name, self.works, self.asked = name, works, 0

    async def stream(self, prompt: Prompt) -> AsyncIterator[Reply]:
        self.asked += 1
        if not self.works:
            raise ModelUnavailableError
        yield Reply(AssistantMessage(text=self.name), Usage(self.name))


@pytest.mark.parametrize(
    ("first", "second", "answer"), [(True, True, "a"), (False, True, "b"), (False, False, None)]
)
def test_the_backup_is_used_only_when_needed(first: bool, second: bool, answer: str | None) -> None:
    models = [Fake("a", first), Fake("b", second)]
    [event] = run(WithBackup(models))
    assert isinstance(event, ModelUnavailableError) if answer is None else event.message.text == answer
    assert models[1].asked == (not first)
