"""How conversations are translated for Gemini, and when another model takes over."""

import base64
from collections.abc import AsyncIterator
from typing import Any

import anyio
import pytest
from genie_agent.llm import gemini
from genie_agent.llm.base import (
    AssistantMessage,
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
from google.genai import errors

PROMPT = Prompt("system", [UserMessage(text="hi")])


def test_signatures_go_back_only_to_the_model_that_made_them() -> None:
    signature = base64.b64encode(b"thought").decode()
    calls = [
        ToolCall(id="1", name="a", arguments={}, signature=signature),
        ToolCall(id="2", name="b", arguments={}),
    ]
    history = [
        UserMessage(text="hi"),
        AssistantMessage(tool_calls=calls, model="m1"),
        ToolMessage(call_id="1", name="a", result={}),
        ToolMessage(call_id="2", name="b", result={}),
        UserMessage(text="thanks"),
    ]
    same: Any = gemini._contents(history, "m1")
    assert [c.role for c in same] == ["user", "model", "user", "user"]
    assert len(same[2].parts) == 2, "results of parallel calls travel together"
    assert [p.thought_signature for p in same[1].parts] == [b"thought", None]
    other: Any = gemini._contents(history, "m2")
    assert [p.thought_signature for p in other[1].parts] == [gemini._SKIP_SIGNATURE, None]


def run(monkeypatch: pytest.MonkeyPatch, failures: list[Exception | None], shown: str = "") -> list[Any]:
    """Each attempt fails with the next entry. None means it answers with the model's name."""

    async def fake(self: Any, model: str, prompt: Prompt) -> AsyncIterator[TextDelta | Reply]:
        failure = failures.pop(0)
        if shown:
            yield TextDelta(shown)
        if failure:
            raise failure
        yield Reply(AssistantMessage(text=model, model=model), Usage(model))

    monkeypatch.setattr(gemini.GeminiModel, "_stream_one", fake)
    monkeypatch.setattr(gemini, "_RETRY_PAUSE_SECONDS", 0)

    async def collect() -> list[Any]:
        model = gemini.GeminiModel("key", ["m1", "m2"], 5)
        return [event async for event in model.stream(PROMPT)]

    return anyio.run(collect)


BUSY = errors.APIError(503, {})


@pytest.mark.parametrize("failure", [errors.APIError(429, {}), BUSY, TimeoutError()])
def test_next_model_takes_over(monkeypatch: pytest.MonkeyPatch, failure: Exception) -> None:
    assert run(monkeypatch, [failure, None])[-1].message.text == "m2"


def test_every_model_gets_a_second_chance(monkeypatch: pytest.MonkeyPatch) -> None:
    assert run(monkeypatch, [BUSY, BUSY, None])[-1].message.text == "m1"
    with pytest.raises(ModelUnavailableError):
        run(monkeypatch, [BUSY] * 4)


def test_no_second_chance_when_the_user_has_waited_long(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gemini, "_RETRY_WITHIN_SECONDS", -1)
    with pytest.raises(ModelUnavailableError):
        run(monkeypatch, [BUSY, BUSY])


def test_half_an_answer_is_withdrawn(monkeypatch: pytest.MonkeyPatch) -> None:
    events = run(monkeypatch, [BUSY, None], shown="Wh")
    assert events[:3] == [TextDelta("Wh"), Restart(), TextDelta("Wh")]


def test_our_own_mistakes_are_not_hidden(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(errors.APIError):
        run(monkeypatch, [errors.APIError(400, {})])
