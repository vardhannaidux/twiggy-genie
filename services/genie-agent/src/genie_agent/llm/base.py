"""What the agent needs from a language model, in no vendor's terms."""

from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, field
from typing import Annotated, Any, Literal, Protocol

from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any]
    # Opaque data some models need back with the call, to continue their reasoning.
    signature: str | None = None


class UserMessage(BaseModel):
    role: Literal["user"] = "user"
    text: str


class AssistantMessage(BaseModel):
    role: Literal["assistant"] = "assistant"
    text: str = ""
    tool_calls: list[ToolCall] = []
    # Signatures are only valid for the model that made them. None if our code wrote this.
    model: str | None = None


class ToolMessage(BaseModel):
    role: Literal["tool"] = "tool"
    call_id: str
    name: str
    result: dict[str, Any]


Message = Annotated[UserMessage | AssistantMessage | ToolMessage, Field(discriminator="role")]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]


@dataclass
class Usage:
    model: str
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass(frozen=True)
class TextDelta:
    text: str


@dataclass(frozen=True)
class Restart:
    """The text so far is void, because another model is starting the answer again."""


@dataclass(frozen=True)
class Reply:
    """The finished message. Always the last thing a stream yields."""

    message: AssistantMessage
    usage: Usage


@dataclass(frozen=True)
class Prompt:
    system: str
    messages: Sequence[Message]
    tools: Sequence[ToolSpec] = field(default_factory=tuple)


class ModelUnavailableError(Exception):
    """No model could answer. The user may try again later."""


class LanguageModel(Protocol):
    def stream(self, prompt: Prompt) -> AsyncIterator[TextDelta | Restart | Reply]: ...
