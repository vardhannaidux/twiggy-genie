"""Google Gemini, with fallback from one model to the next."""

import asyncio
import base64
import logging
import time
from collections.abc import AsyncIterator, Sequence
from uuid import uuid4

import httpx2
from google import genai
from google.genai import errors, types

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

# Documented value for calls that carry no signature valid for the current model,
# which happens after a fallback.
_SKIP_SIGNATURE = b"skip_thought_signature_validator"
_OVERLOADED = {408, 429, 500, 502, 503, 504}
_RETRY_WITHIN_SECONDS = 15
_RETRY_PAUSE_SECONDS = 2


class GeminiModel:
    def __init__(
        self, api_key: str, models: Sequence[str], first_token_seconds: float, has_backup: bool = False
    ) -> None:
        self._client = genai.Client(api_key=api_key)
        self._models = models
        self._first_token_seconds = first_token_seconds
        # With another provider waiting, a second round here would only keep the user waiting.
        self._rounds = 1 if has_backup else 2

    async def stream(self, prompt: Prompt) -> AsyncIterator[TextDelta | Restart | Reply]:
        """Try each model, then, without a backup, all once more if that would not take too long."""
        started = time.monotonic()
        for attempt, model in enumerate([*self._models] * self._rounds):
            if attempt == len(self._models):
                if time.monotonic() - started > _RETRY_WITHIN_SECONDS:
                    break
                await asyncio.sleep(_RETRY_PAUSE_SECONDS)
            shown = False
            try:
                async for event in self._stream_one(model, prompt):
                    shown = True
                    yield event
                return
            except (errors.APIError, TimeoutError, httpx2.TransportError, OSError) as error:
                code = getattr(error, "code", None)
                logger.warning("Model %s failed: %s %s", model, type(error).__name__, code)
                if isinstance(error, errors.APIError) and code not in _OVERLOADED:
                    raise
            if shown:
                yield Restart()
        raise ModelUnavailableError

    async def _stream_one(self, model: str, prompt: Prompt) -> AsyncIterator[TextDelta | Reply]:
        config = types.GenerateContentConfig(
            system_instruction=prompt.system,
            temperature=0.2,
            tools=[
                types.Tool(
                    function_declarations=[
                        types.FunctionDeclaration(
                            name=tool.name,
                            description=tool.description,
                            parameters_json_schema=tool.parameters,
                        )
                        for tool in prompt.tools
                    ]
                )
            ],
            # Our own loop runs the tools, so that every call passes the gate.
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        message = AssistantMessage(model=model)
        usage = Usage(model=model)
        async with asyncio.timeout(self._first_token_seconds) as first_token:
            chunks = await self._client.aio.models.generate_content_stream(
                model=model, contents=_contents(prompt.messages, model), config=config
            )
            async for chunk in chunks:
                # Once an answer has begun, allow each further piece the same time.
                first_token.reschedule(asyncio.get_running_loop().time() + self._first_token_seconds)
                if chunk.usage_metadata:
                    usage.input_tokens = chunk.usage_metadata.prompt_token_count or 0
                    usage.output_tokens = (chunk.usage_metadata.candidates_token_count or 0) + (
                        chunk.usage_metadata.thoughts_token_count or 0
                    )
                for part in _parts(chunk):
                    if part.function_call and part.function_call.name:
                        message.tool_calls.append(_tool_call(part, part.function_call))
                    elif part.text and not part.thought:
                        message.text += part.text
                        yield TextDelta(part.text)
        yield Reply(message, usage)


def _parts(chunk: types.GenerateContentResponse) -> list[types.Part]:
    if not chunk.candidates or not chunk.candidates[0].content:
        return []
    return chunk.candidates[0].content.parts or []


def _tool_call(part: types.Part, call: types.FunctionCall) -> ToolCall:
    signature = base64.b64encode(part.thought_signature).decode() if part.thought_signature else None
    return ToolCall(
        id=call.id or uuid4().hex, name=call.name or "", arguments=call.args or {}, signature=signature
    )


def _contents(messages: Sequence[Message], model: str) -> list[types.ContentUnion]:
    contents: list[types.ContentUnion] = []
    results: list[types.Part] = []
    for message in messages:
        if isinstance(message, ToolMessage):
            # Results of parallel calls must travel together in one turn.
            response = types.FunctionResponse(id=message.call_id, name=message.name, response=message.result)
            results.append(types.Part(function_response=response))
            continue
        if results:
            contents.append(types.Content(role="user", parts=results))
            results = []
        if isinstance(message, UserMessage):
            contents.append(types.Content(role="user", parts=[types.Part(text=message.text)]))
        else:
            contents.append(types.Content(role="model", parts=_model_parts(message, model)))
    if results:
        contents.append(types.Content(role="user", parts=results))
    return contents


def _model_parts(message: AssistantMessage, model: str) -> list[types.Part]:
    parts = [types.Part(text=message.text)] if message.text else []
    for index, call in enumerate(message.tool_calls):
        signature = None
        if message.model == model and call.signature:
            signature = base64.b64decode(call.signature)
        elif message.model != model and index == 0:
            signature = _SKIP_SIGNATURE
        function_call = types.FunctionCall(id=call.id, name=call.name, args=call.arguments)
        parts.append(types.Part(function_call=function_call, thought_signature=signature))
    return parts
