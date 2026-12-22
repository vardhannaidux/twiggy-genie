"""What the browser receives while Genie works, in order, as server-sent events."""

import json
from dataclasses import dataclass
from typing import Any, Literal

EventName = Literal[
    "conversation",
    "text",
    "text_reset",
    "tool_start",
    "tool_end",
    "cart",
    "preview",
    "order",
    "error",
    "done",
]


@dataclass(frozen=True)
class Event:
    name: EventName
    data: dict[str, Any]

    def encode(self) -> str:
        # json.dumps escapes line breaks, which would otherwise split the event.
        return f"event: {self.name}\ndata: {json.dumps(self.data, ensure_ascii=False)}\n\n"
