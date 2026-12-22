"""Pushes order updates to the browser as server-sent events."""

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from twiggy_shared.contracts import OrderOut

from commerce_api.api.dependencies import BearerToken
from commerce_api.errors import ApiError, unauthenticated
from commerce_api.services import accounts, orders
from commerce_api.services.context import Context

router = APIRouter(prefix="/api", tags=["cart and orders"])

# While an order can be cancelled, look often enough to show a cancellation made elsewhere.
CANCEL_CHECK_SECONDS = 3
# A comment line this often stops proxies from closing a quiet connection.
HEARTBEAT_SECONDS = 15


@router.get("/orders/{order_id}/events", response_class=StreamingResponse)
async def order_events(order_id: str, token: BearerToken, request: Request) -> StreamingResponse:
    """An `order` event now and at every change, until the order is delivered or cancelled."""

    def look() -> tuple[OrderOut, datetime | None]:
        # A new session each time. Holding one would tie up a connection for minutes.
        with request.app.state.session_factory() as session:
            user = accounts.find_user_by_token(session, token)
            if user is None:
                raise unauthenticated()
            context = Context(user=user, now=datetime.now(UTC), settings=request.app.state.settings)
            return orders.watch_order(session, order_id, context)

    # Before the stream starts, so that a wrong id is still a normal 404.
    order, next_change = await asyncio.to_thread(look)

    async def stream() -> AsyncIterator[str]:
        nonlocal order, next_change
        yield _event(order)
        while next_change is not None:
            # Stage times are known in advance, so nothing asks the database in between.
            wait = max(0.0, (next_change - datetime.now(UTC)).total_seconds())
            if order.can_cancel:
                wait = min(wait, CANCEL_CHECK_SECONDS)
            await asyncio.sleep(min(wait, HEARTBEAT_SECONDS))
            if wait > HEARTBEAT_SECONDS:
                yield ": still here\n\n"
                continue
            try:
                latest, next_change = await asyncio.to_thread(look)
            except ApiError:
                return  # Logged out meanwhile.
            if latest.status != order.status:
                yield _event(latest)
            order = latest

    headers = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}
    return StreamingResponse(stream(), media_type="text/event-stream", headers=headers)


def _event(order: OrderOut) -> str:
    return f"event: order\ndata: {order.model_dump_json()}\n\n"
