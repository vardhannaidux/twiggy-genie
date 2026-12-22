"""Serves all backend services from one address.

They stay separate: the MCP server reaches the Commerce API over HTTP, here as
well as when they run apart.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from commerce_api.main import create_app as create_commerce_app
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.types import Receive, Scope, Send
from twiggy_mcp.config import McpSettings
from twiggy_mcp.server import build_mcp_app


def create_app() -> Starlette:
    commerce = create_commerce_app()
    mcp = build_mcp_app(McpSettings())

    async def dispatch(scope: Scope, receive: Receive, send: Send) -> None:
        # Accept /mcp/ too. Redirecting it would make some clients drop their token.
        if scope["path"].rstrip("/") == "/mcp":
            await mcp.app({**scope, "path": "/mcp", "raw_path": b"/mcp"}, receive, send)
        else:
            await commerce(scope, receive, send)

    async def home(request: Request) -> JSONResponse:
        base = str(request.base_url).rstrip("/")
        return JSONResponse({"service": "Twiggy Genie", "mcp": f"{base}/mcp", "api_docs": f"{base}/docs"})

    @asynccontextmanager
    async def lifespan(_: Starlette) -> AsyncIterator[None]:
        # A mounted application's own lifespan never runs, so start both here.
        async with commerce.router.lifespan_context(commerce), mcp.running():
            yield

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
