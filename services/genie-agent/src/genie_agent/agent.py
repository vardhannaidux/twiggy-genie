"""Genie's loop: one user message in, a stream of events out.

GATHERING: the AI searches and fills the cart through MCP tools.
AWAITING_CONFIRMATION: state.pending holds a preview, and code waits for the user's yes.
ORDERED: code, never the AI, has called place_order.
"""

import logging
import re
import time
from collections.abc import AsyncIterator, Sequence
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from genie_agent import gate, prompts, views
from genie_agent.events import Event
from genie_agent.intent import (
    agrees,
    asks_to_cancel,
    claims_an_order,
    is_clear_yes,
    named_restaurant,
    reply_language,
)
from genie_agent.llm.base import (
    AssistantMessage,
    LanguageModel,
    Message,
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
from genie_agent.mcp_session import McpSession, ToolOutcome
from genie_agent.state import ConversationState, PendingOrder
from genie_agent.swap import Swap, find_swap

logger = logging.getLogger(__name__)

INDIA = ZoneInfo("Asia/Kolkata")
MAX_TOOL_CALLS = 10
# The AI sees this many recent user messages. Limits, cart and orders are kept separately.
REMEMBERED_TURNS = 10
_RETRY_PREVIEW = {"CONFIRMATION_EXPIRED", "CONFIRMATION_STALE", "CONFIRMATION_USED", "CONFIRMATION_INVALID"}


class Turn:
    """Handles one message or button press. `usage` can be read afterwards."""

    def __init__(
        self,
        model: LanguageModel,
        session: McpSession,
        tools: Sequence[ToolSpec],
        profile: dict[str, Any],
        state: ConversationState,
        usual: Sequence[dict[str, Any]] = (),
    ) -> None:
        self._model, self._session, self._profile, self._state = model, session, profile, state
        self._usual = usual
        gate.remember_usual(usual, state)
        self._tools = [tool for tool in tools if tool.name not in gate.HIDDEN_TOOLS]
        self._previewed = False
        self._may_cancel = False
        # Set when a tool showed a real order in this turn, so the AI may talk about it.
        self._saw_order = False
        # Cart dishes ruled out by what the user just said.
        self._unsafe: list[dict[str, Any]] = []
        self._swap: Swap | None = None
        self._restaurant: str | None = None
        self.usage: list[Usage] = []
        self.tool_calls = 0

    async def reply(self, text: str) -> AsyncIterator[Event]:
        state = self._state
        previous = [m.text for m in state.messages if isinstance(m, UserMessage)][-1:]
        state.messages.append(UserMessage(text=text))
        state.language = reply_language(text, state.language)
        if state.pending and state.pending.typed_yes_counts and is_clear_yes(text):
            async for event in self._place(state.pending):
                yield event
            return
        failed_before, state.last_turn_failed = state.last_turn_failed, False
        if state.pending and failed_before and is_clear_yes(text):
            # A change such as "make it two" may have been lost, so they must see what they agree to.
            async for event in self._preview_again("Your last message was lost. Please check the order."):
                yield event
            return
        if state.pending:
            state.pending.typed_yes_counts = False
        if state.offered_limits and agrees(text):
            state.limits = state.offered_limits
        state.offered_limits = None
        before = state.limits
        state.limits = before.updated_from(text)
        if state.limits != before:
            # "Wait, I am allergic to peanuts" after a preview. The Confirm button must stop working too.
            state.pending = None
        food_rules_changed = (before.diet, before.avoid) != (state.limits.diet, state.limits.avoid)
        # "Cancel my order" then "yes" to the AI's question also counts.
        self._may_cancel = asks_to_cancel(text) or (
            is_clear_yes(text) and any(asks_to_cancel(p) for p in previous)
        )
        async for event in self._think(text, food_rules_changed):
            yield event
        if self._unsafe and (cart := await self._session.call("view_cart", {})).ok:
            # The AI takes them out but then only says "Your cart is empty".
            left = {item["dish_id"] for item in cart.data["items"]}
            if removed := [item for item in self._unsafe if item["dish_id"] not in left]:
                yield self._add(views.removed_text(removed, state.language))
        new = [a for a in state.limits.avoid if a not in before.avoid and a not in self._profile["allergens"]]
        if new and re.search("allerg", text, re.IGNORECASE):
            yield self._add(views.save_allergy_text(new, state.language))

    async def confirm(self) -> AsyncIterator[Event]:
        """The Confirm button."""
        pending = self._state.pending
        if pending is None:
            yield Event("error", {"code": "NOTHING_TO_CONFIRM", "message": "There is no order to confirm."})
            return
        self._state.messages.append(UserMessage(text="Confirm"))
        async for event in self._place(pending):
            yield event

    async def _think(self, text: str, food_rules_changed: bool) -> AsyncIterator[Event]:
        cart = await self._session.call("view_cart", {})
        if not cart.ok:
            yield self._say("I could not reach the ordering service. Please try again in a moment.")
            return
        await self._learn_dishes(cart.data)
        if food_rules_changed and cart.data["items"]:
            flagged = gate.flag_cart(cart.data, self._state)
            self._unsafe = [item for item in flagged["items"] if item["unsafe_reasons"]]
            yield Event("cart", flagged)
        self._restaurant = named_restaurant(text)
        self._swap = find_swap(text, cart.data["items"], self._state.dishes)
        try:
            while self.tool_calls < MAX_TOOL_CALLS:
                system = prompts.system_prompt(
                    self._profile,
                    gate.flag_cart(cart.data, self._state),
                    self._state,
                    self._usual,
                    datetime.now(INDIA),
                )
                reply: Reply | None = None
                async for part in self._model.stream(Prompt(system, self._recent(), self._tools)):
                    if isinstance(part, TextDelta):
                        yield Event("text", {"text": part.text})
                    elif isinstance(part, Restart):
                        yield Event("text_reset", {})
                    else:
                        reply = part
                if reply is None:
                    raise ModelUnavailableError
                self.usage.append(reply.usage)
                # After an order and with an empty cart, "it is on its way" can be about that order.
                may_mention = self._saw_order or (self._state.last_order_id and not cart.data["items"])
                untrue = claims_an_order(reply.message.text) and not may_mention
                if untrue:
                    yield Event("text_reset", {})
                    reply.message.text = ""
                if not reply.message.tool_calls:
                    if untrue and cart.data["items"]:
                        async for event in self._preview_again("This has not been ordered yet."):
                            yield event
                    elif untrue:
                        yield self._say("Nothing has been ordered in this chat yet. What would you like?")
                    elif reply.message.text:
                        self._state.messages.append(reply.message)
                    else:
                        yield self._say("Sorry, I did not get that. Could you say it another way?")
                    return
                results: list[Message] = []
                for call in reply.message.tool_calls:
                    async for event in self._run(call, results):
                        yield event
                # Added together, so the history never holds a call without its result.
                self._state.messages += [reply.message, *results]
                if self._previewed and self._state.pending:
                    yield self._say(views.preview_text(self._state.pending.preview))
                    return
                cart = await self._session.call("view_cart", {})
            yield self._say("I looked at a lot of options without settling on one. Could you narrow it down?")
        except ModelUnavailableError:
            message = "The AI is busy right now. Please try again in a minute. Your cart is safe."
            self._state.messages.append(AssistantMessage(text=message))
            self._state.last_turn_failed = True
            yield Event("error", {"code": "MODEL_BUSY", "message": message})

    async def _learn_dishes(self, cart: dict[str, Any]) -> None:
        """Dishes added on the menu page were never shown in the chat, but its limits apply to them too."""
        if all(item["dish_id"] in self._state.dishes for item in cart["items"]):
            return
        menu = await self._session.call("get_menu", {"restaurant_id": cart["restaurant"]["id"]})
        if menu.ok:
            gate.remember_dishes("get_menu", menu.data, self._state)

    def _recent(self) -> list[Message]:
        messages = self._state.messages
        starts = [index for index, message in enumerate(messages) if isinstance(message, UserMessage)]
        return messages[starts[-REMEMBERED_TURNS:][0] :]

    async def _run(self, call: ToolCall, results: list[Message]) -> AsyncIterator[Event]:
        """Run one requested tool, showing it to the user even if it is blocked."""
        self.tool_calls += 1
        started = time.perf_counter()
        blocked: gate.Blocked | None = None
        arguments = call.arguments
        try:
            arguments = gate.checked_arguments(
                call, self._state, self._may_cancel, self._swap, self._restaurant
            )
        except gate.Blocked as error:
            blocked = error
        yield Event("tool_start", {"id": call.id, "name": call.name, "arguments": arguments})
        if blocked is None:
            outcome = await self._session.call(call.name, arguments)
            if outcome.ok and call.name == "preview_order":
                await self._learn_dishes(outcome.data)
            try:
                if outcome.ok:
                    self._apply(call.name, outcome.data)
            except gate.Blocked as error:
                blocked = error
        if blocked is not None:
            outcome = ToolOutcome(False, blocked.data)
        for_model = self._for_model(call.name, outcome)
        results.append(ToolMessage(call_id=call.id, name=call.name, result=for_model))
        yield Event(
            "tool_end",
            {
                "id": call.id,
                "name": call.name,
                "ok": outcome.ok,
                "blocked_by_genie": blocked is not None,
                "duration_ms": round((time.perf_counter() - started) * 1000),
                "result": for_model,
            },
        )
        if outcome.ok and call.name in {"add_to_cart", "view_cart"}:
            yield Event("cart", gate.flag_cart(outcome.data, self._state))
        elif outcome.ok and call.name == "preview_order":
            yield Event("preview", views.public_preview(outcome.data))
        elif outcome.ok and call.name in {"track_order", "cancel_order"}:
            self._saw_order = True
            yield Event("order", outcome.data)

    def _apply(self, tool: str, data: dict[str, Any]) -> None:
        """Update what the conversation knows after a successful tool call."""
        gate.remember_dishes(tool, data, self._state)
        if tool == "get_menu":
            gate.mark_conflicts(data, self._state.limits)
            gate.hide_non_swaps(tool, data, self._swap)
        elif tool == "search_restaurants":
            gate.hide_non_swaps(tool, data, self._swap)
        elif tool == "add_to_cart":
            # The preview no longer matches the cart.
            self._state.pending = None
            self._previewed = False
            self._state.offered_limits = gate.higher_total(data["total"], self._state.limits)
        elif tool == "preview_order":
            gate.check_preview(data, self._state)
            self._wait_for_yes(data["confirmation_id"], data["expires_at"], views.public_preview(data))
            self._previewed = True

    def _wait_for_yes(self, confirmation_id: str, expires_at: Any, preview: dict[str, Any]) -> None:
        self._state.pending = PendingOrder.model_validate(
            {"confirmation_id": confirmation_id, "expires_at": expires_at, "preview": preview}
        )

    @staticmethod
    def _for_model(tool: str, outcome: ToolOutcome) -> dict[str, Any]:
        if not outcome.ok:
            return {"error": outcome.data}
        if tool == "preview_order":
            return {"status": "shown to the user, waiting for their yes"}
        return views.for_model(tool, outcome.data)

    async def _place(self, pending: PendingOrder) -> AsyncIterator[Event]:
        """The only code that places an order. Runs only on the user's own yes."""
        # Cleared first, so no failure below can lead to a second attempt with the same id.
        self._state.pending = None
        self.tool_calls += 1
        started = time.perf_counter()
        event_id = f"place-{len(self._state.messages)}"
        yield Event("tool_start", {"id": event_id, "name": "place_order", "arguments": {}})
        outcome = await self._session.call("place_order", {"confirmation_id": pending.confirmation_id})
        shown = {k: v for k, v in outcome.data.items() if k != "confirmation_id"}
        yield Event(
            "tool_end",
            {
                "id": event_id,
                "name": "place_order",
                "ok": outcome.ok,
                "blocked_by_genie": False,
                "duration_ms": round((time.perf_counter() - started) * 1000),
                "result": shown if outcome.ok else {"error": shown},
            },
        )
        if outcome.ok and outcome.data["status"] == "placed":
            order = outcome.data["order"]
            self._state.last_order_id = order["id"]
            yield Event("order", order)
            yield self._say(views.placed_text(order))
        elif outcome.ok:
            preview = pending.preview | {
                "expires_at": outcome.data["expires_at"],
                "requires_reconfirmation": False,
                "reconfirmation_reasons": outcome.data["reasons"],
            }
            self._wait_for_yes(outcome.data["confirmation_id"], outcome.data["expires_at"], preview)
            yield Event("preview", preview)
            yield self._say(views.reconfirm_text(outcome.data))
        elif outcome.data["code"] in _RETRY_PREVIEW:
            async for event in self._preview_again():
                yield event
        else:
            yield self._say(f"I could not place the order. {outcome.data['message']}")

    async def _preview_again(
        self, why: str = "That preview is out of date, so I made a new one."
    ) -> AsyncIterator[Event]:
        """The preview was too old or the cart changed, so the user must see the order again."""
        outcome = await self._session.call("preview_order", {})
        if not outcome.ok:
            yield self._say(f"I could not place the order. {outcome.data['message']}")
            return
        await self._learn_dishes(outcome.data)
        try:
            self._apply("preview_order", outcome.data)
        except gate.Blocked as error:
            yield self._say(f"Your cart changed, so I did not order. {error}")
            return
        preview = views.public_preview(outcome.data)
        yield Event("preview", preview)
        yield self._say(f"{why}\n\n{views.preview_text(preview)}")

    def _add(self, text: str) -> Event:
        """A closing line in the same message as the answer."""
        last = self._state.messages[-1]
        if not isinstance(last, AssistantMessage) or last.tool_calls:
            return self._say(text)
        last.text += f"\n\n{text}"
        return Event("text", {"text": f"\n\n{text}"})

    def _say(self, text: str) -> Event:
        """Text written by code rather than the AI."""
        self._state.messages.append(AssistantMessage(text=text))
        return Event("text", {"text": text})
