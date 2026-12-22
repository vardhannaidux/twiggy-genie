"""Genie's web API: chat, the Confirm button, and restoring a conversation."""

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from typing import Annotated, Any
from uuid import UUID

import httpx2
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, BeforeValidator, StringConstraints
from sqlalchemy import create_engine
from twiggy_shared.rate_limit import RateLimiter

from genie_agent.agent import Turn
from genie_agent.config import AgentSettings
from genie_agent.events import Event
from genie_agent.llm.backup import WithBackup
from genie_agent.llm.base import AssistantMessage, LanguageModel, ToolSpec, UserMessage
from genie_agent.llm.gemini import GeminiModel
from genie_agent.llm.groq import GroqModel
from genie_agent.mcp_session import open_session
from genie_agent.state import ConversationState
from genie_agent.store import ConversationStore

logger = logging.getLogger(__name__)

# The AI can think for many seconds. A comment line this often keeps the connection from looking dead.
HEARTBEAT_SECONDS = 5

DAY_SECONDS = 24 * 60 * 60
router = APIRouter(prefix="/agent", tags=["agent"])


class ChatRequest(BaseModel):
    conversation_id: UUID | None = None
    # PostgreSQL cannot store a zero byte.
    message: Annotated[
        str,
        BeforeValidator(lambda v: v.replace("\0", "") if isinstance(v, str) else v),
        StringConstraints(min_length=1, max_length=1000, strip_whitespace=True),
    ]


class ConfirmRequest(BaseModel):
    conversation_id: UUID


class ChatMessage(BaseModel):
    role: str
    text: str


class ConversationOut(BaseModel):
    id: UUID
    messages: list[ChatMessage]
    preview: dict[str, Any] | None
    last_order_id: str | None


class Services:
    """What requests share. Lives as long as the application."""

    def __init__(self, settings: AgentSettings, model: LanguageModel | None) -> None:
        self.settings = settings
        self.model = model or self._configured(settings)
        self.engine = create_engine(
            settings.database_url.get_secret_value(),
            # Same reasons as in the Commerce API: Neon drops idle connections and pools others.
            pool_pre_ping=True,
            connect_args={"prepare_threshold": None},
        )
        self.store = ConversationStore(self.engine)
        self.http = httpx2.AsyncClient(base_url=str(settings.commerce_api_url), timeout=20)
        self.limiter = RateLimiter(window_seconds=DAY_SECONDS)
        # Conversations being answered now. Enough for one process, like the rate limits.
        self.busy: set[UUID] = set()
        self.tasks: set[asyncio.Task[None]] = set()
        # The same for every user, so fetched once.
        self.tools: list[ToolSpec] = []

    @staticmethod
    def _configured(settings: AgentSettings) -> LanguageModel | None:
        wait = settings.llm_first_token_seconds
        models: list[LanguageModel] = []
        if key := settings.gemini_api_key:
            has_backup = settings.groq_api_key is not None
            models.append(GeminiModel(key.get_secret_value(), settings.models, wait, has_backup))
        if key := settings.groq_api_key:
            models.append(GroqModel(key.get_secret_value(), settings.backup_models, wait))
        return WithBackup(models) if models else None

    async def close(self) -> None:
        if self.tasks:
            await asyncio.wait(self.tasks, timeout=20)
        await self.http.aclose()
        self.engine.dispose()


@dataclass(frozen=True)
class User:
    id: UUID
    token: str
    profile: dict[str, Any]
    usual: list[dict[str, Any]] = field(default_factory=list)


def _services(request: Request) -> Services:
    services: Services = request.app.state.agent
    return services


ServicesDep = Annotated[Services, Depends(_services)]


async def _user(request: Request, services: ServicesDep) -> User:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "A valid bearer token is required.")
    response = await services.http.get("/api/me", headers={"Authorization": f"Bearer {token}"})
    if response.status_code == 401:
        raise HTTPException(401, "A valid bearer token is required.")
    response.raise_for_status()
    me = response.json()
    return User(UUID(me["id"]), token, me["profile"])


UserDep = Annotated[User, Depends(_user)]


async def _usual(services: Services, user: User) -> list[dict[str, Any]]:
    """Nice to have, so a failure here must not stop the chat."""
    try:
        response = await services.http.get("/api/me/usual", headers={"Authorization": f"Bearer {user.token}"})
        response.raise_for_status()
    except httpx2.HTTPError:
        logger.warning("Could not load usual dishes", exc_info=True)
        return []
    usual: list[dict[str, Any]] = response.json()
    return usual


async def _load(services: Services, conversation_id: UUID, user: User) -> ConversationState:
    state = await asyncio.to_thread(services.store.load, conversation_id, user.id)
    if state is None:
        raise HTTPException(404, "Conversation not found.")
    return state


def _check_limits(services: Services, user: User) -> None:
    settings = services.settings
    for key, limit in (
        (str(user.id), settings.chat_messages_per_day),
        ("all", settings.chat_messages_per_day_total),
    ):
        if services.limiter.retry_after(key, limit):
            raise HTTPException(429, "The daily chat limit is reached. You can still order from the menu.")


@router.post("/chat")
async def chat(body: ChatRequest, user: UserDep, services: ServicesDep) -> StreamingResponse:
    if services.model is None:
        raise HTTPException(503, "Chat is not set up on this server.")
    _check_limits(services, user)
    conversation_id = body.conversation_id or await asyncio.to_thread(services.store.create, user.id)
    user = replace(user, usual=await _usual(services, user))
    return await _respond(services, user, conversation_id, lambda turn: turn.reply(body.message))


@router.post("/confirm")
async def confirm(body: ConfirmRequest, user: UserDep, services: ServicesDep) -> StreamingResponse:
    return await _respond(services, user, body.conversation_id, lambda turn: turn.confirm())


@router.get("/conversations/{conversation_id}")
async def read_conversation(conversation_id: UUID, user: UserDep, services: ServicesDep) -> ConversationOut:
    state = await _load(services, conversation_id, user)
    return ConversationOut(
        id=conversation_id,
        messages=[
            ChatMessage(role=m.role, text=m.text)
            for m in state.messages
            if isinstance(m, UserMessage | AssistantMessage) and m.text
        ],
        preview=state.pending.preview if state.pending else None,
        last_order_id=state.last_order_id,
    )


async def _respond(
    services: Services, user: User, conversation_id: UUID, start: Callable[[Turn], AsyncIterator[Event]]
) -> StreamingResponse:
    if conversation_id in services.busy:
        raise HTTPException(409, "Genie is still answering your last message.")
    services.busy.add(conversation_id)
    try:
        state = await _load(services, conversation_id, user)
    except BaseException:
        services.busy.discard(conversation_id)
        raise
    queue: asyncio.Queue[Event | None] = asyncio.Queue()

    async def work() -> None:
        try:
            queue.put_nowait(Event("conversation", {"id": str(conversation_id)}))
            await _run_turn(services, user, state, start, queue.put_nowait)
        except Exception:
            logger.exception("Turn failed in conversation %s", conversation_id)
            message = "Something went wrong on our side. Please try again."
            queue.put_nowait(Event("error", {"code": "INTERNAL_ERROR", "message": message}))
        finally:
            try:
                await asyncio.to_thread(services.store.save, conversation_id, state)
            except Exception:
                logger.exception("Could not save conversation %s", conversation_id)
            services.busy.discard(conversation_id)
            queue.put_nowait(None)

    # A task of its own, so that closing the page cannot stop an order halfway.
    task = asyncio.create_task(work())
    services.tasks.add(task)
    task.add_done_callback(services.tasks.discard)

    async def stream() -> AsyncIterator[str]:
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), HEARTBEAT_SECONDS)
            except TimeoutError:
                yield ": still here\n\n"
                continue
            if event is None:
                return
            yield event.encode()

    # X-Accel-Buffering asks proxies to pass each event on at once.
    headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)


async def _run_turn(
    services: Services,
    user: User,
    state: ConversationState,
    start: Callable[[Turn], AsyncIterator[Event]],
    send: Callable[[Event], None],
) -> None:
    async with open_session(services.settings.mcp_endpoint, user.token) as session:
        if not services.tools:
            services.tools = await session.tools()
        # The Confirm button works without an AI, so services.model may be None there.
        turn = Turn(services.model or _NoModel(), session, services.tools, user.profile, state, user.usual)
        async for event in start(turn):
            send(event)
    usage = [vars(u) for u in turn.usage]
    logger.info("Turn used %d tool calls and %s", turn.tool_calls, usage)
    send(Event("done", {"tool_calls": turn.tool_calls, "usage": usage}))


class _NoModel:
    def stream(self, prompt: object) -> AsyncIterator[Any]:
        raise RuntimeError("Chat is refused earlier when no model is configured")


def create_app(settings: AgentSettings | None = None, model: LanguageModel | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        services = Services(settings or AgentSettings(), model)
        app.state.agent = services
        yield
        await services.close()

    app = FastAPI(title="Genie agent", version="0.1.0", lifespan=lifespan)
    app.include_router(router)

    @app.exception_handler(HTTPException)
    async def refused(_: Request, error: HTTPException) -> JSONResponse:
        codes = {401: "UNAUTHENTICATED", 404: "NOT_FOUND", 409: "BUSY", 429: "RATE_LIMITED", 503: "CHAT_OFF"}
        code = codes.get(error.status_code, "HTTP_ERROR")
        body = {"error": {"code": code, "message": error.detail, "details": {}}}
        return JSONResponse(body, status_code=error.status_code)

    return app
