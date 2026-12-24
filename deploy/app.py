"""Serves all backend services from one address.

They stay separate: the MCP server reaches the Commerce API over HTTP, here as
well as when they run apart.
"""

import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
from commerce_api.main import create_app as create_commerce_app
from genie_agent.llm.base import LanguageModel
from genie_agent.main import create_app as create_agent_app
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.types import Receive, Scope, Send
from twiggy_mcp.config import McpSettings
from twiggy_mcp.server import build_mcp_app

from deploy.keep_awake import keep_awake


def create_app(model: LanguageModel | None = None) -> Starlette:
    """Tests pass a scripted model. Otherwise the agent builds its own from settings."""
    commerce = create_commerce_app()
    agent = create_agent_app(model=model)
    mcp = build_mcp_app(McpSettings())

    async def dispatch(scope: Scope, receive: Receive, send: Send) -> None:
        # Accept /mcp/ too. Redirecting it would make some clients drop their token.
        if scope["path"].rstrip("/") == "/mcp":
            await mcp.app({**scope, "path": "/mcp", "raw_path": b"/mcp"}, receive, send)
        elif scope["path"].startswith("/agent/"):
            await agent(scope, receive, send)
        else:
            await commerce(scope, receive, send)

    async def home(request: Request) -> JSONResponse:
        base = str(request.base_url).rstrip("/")
        return JSONResponse({"service": "Twiggy Genie", "mcp": f"{base}/mcp", "api_docs": f"{base}/docs"})

    @asynccontextmanager
    async def lifespan(_: Starlette) -> AsyncIterator[None]:
        # A mounted application's own lifespan never runs, so start them here.
        async with (
            commerce.router.lifespan_context(commerce),
            mcp.running(),
            agent.router.lifespan_context(agent),
            httpx2.AsyncClient(timeout=30) as http,
        ):
            # Render sets this address. Anywhere else there is nothing to keep awake.
            url = os.environ.get("RENDER_EXTERNAL_URL")
            visits = asyncio.create_task(keep_awake(url, http)) if url else None
            try:
                yield
            finally:
                if visits:
                    visits.cancel()

    return Starlette(
        routes=[Route("/", home), Mount("/", app=dispatch)],
        middleware=[
            # Any site may call us, but only with a token it was given. There are no cookies.
            Middleware(
                CORSMiddleware,
                allow_origins=["*"],
                allow_methods=["*"],
                allow_headers=["*"],
                expose_headers=["WWW-Authenticate", "Mcp-Session-Id"],
            )
        ],
        lifespan=lifespan,
    )


app = create_app()
