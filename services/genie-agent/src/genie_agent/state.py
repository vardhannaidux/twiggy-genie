"""Everything a conversation remembers. Saved as JSON between messages."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel

from genie_agent.limits import Limits
from genie_agent.llm.base import Message


class PendingOrder(BaseModel):
    """A previewed order waiting for the user's yes."""

    # Kept from the AI, which has no use for it.
    confirmation_id: str
    expires_at: datetime
    preview: dict[str, Any]
    # True only until the next message. Later, a "yes" may answer something else,
    # so only the Confirm button counts.
    typed_yes_counts: bool = True


class SeenDish(BaseModel):
    """What the chat limits need to know about a dish a tool has shown."""

    # Defaults let conversations saved before these fields existed still load.
    name: str = ""
    restaurant: str = ""
    spice_level: int = 0
    veg_type: str
    jain_friendly: bool
    allergens: list[str]


class ConversationState(BaseModel):
    messages: list[Message] = []
    limits: Limits = Limits()
    pending: PendingOrder | None = None
    # A higher total or time we asked about. A yes to that question accepts it.
    offered_limits: Limits | None = None
    # Dishes shown by tools in this conversation, by id.
    dishes: dict[str, SeenDish] = {}
    last_order_id: str | None = None
    language: str = "English"
    # The AI could not answer the last message, so nothing the user asked for in it was done.
    last_turn_failed: bool = False
