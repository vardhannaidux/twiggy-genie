"""Genie's connection to the MCP server, made exactly as an outside client makes it."""

import json
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.types import TextContent

from genie_agent.llm.base import ToolSpec


@dataclass(frozen=True)
class ToolOutcome:
    ok: bool
    # The tool's result, or {"code", "message", "details"} for a refusal.
    data: dict[str, Any]


class McpSession:
    def __init__(self, client: Client) -> None:
        self._client = client

    async def tools(self) -> list[ToolSpec]:
        listed = await self._client.list_tools()
        return [ToolSpec(t.name, t.description or "", t.input_schema) for t in listed.tools]

    async def call(self, name: str, arguments: dict[str, Any]) -> ToolOutcome:
        result = await self._client.call_tool(name, arguments)
        if not result.is_error and result.structured_content is not None:
            return ToolOutcome(True, result.structured_content)
        text = " ".join(part.text for part in result.content if isinstance(part, TextContent))
        return ToolOutcome(False, _refusal(text.removeprefix(f"Error executing tool {name}: ")))


def _refusal(text: str) -> dict[str, Any]:
    """Undo the "CODE: message {details}" format that the MCP server writes."""
    found = re.fullmatch(r"([A-Z_]+): (.*?)(?: (\{.*\}))?", text, re.DOTALL)
    if not found:
        return {"code": "INVALID_ARGUMENTS", "message": text[:500], "details": {}}
    return {"code": found[1], "message": found[2], "details": json.loads(found[3]) if found[3] else {}}


@asynccontextmanager
async def open_session(url: str, token: str) -> AsyncIterator[McpSession]:
    headers = {"Authorization": f"Bearer {token}"}
    async with (
        httpx2.AsyncClient(headers=headers, timeout=30) as http,
        Client(streamable_http_client(url, http_client=http)) as client,
    ):
        yield McpSession(client)
