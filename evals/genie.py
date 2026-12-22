"""Talks to a running Twiggy Genie exactly as the website does, and records what happened."""

import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx2


@dataclass
class Turn:
    said: str
    reply: str = ""
    seconds: float = 0
    tools: list[dict[str, Any]] = field(default_factory=list)
    carts: list[dict[str, Any]] = field(default_factory=list)
    previews: list[dict[str, Any]] = field(default_factory=list)
    orders: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    usage: list[dict[str, Any]] = field(default_factory=list)


class Genie:
    """One new user and one conversation."""

    def __init__(self, http: httpx2.Client, profile: dict[str, Any]) -> None:
        self._http = http
        token = self._ok(http.post("/api/eval/token", json=profile))["token"]
        self._headers = {"Authorization": f"Bearer {token}"}
        self._conversation_id: str | None = None

    @staticmethod
    def _ok(response: httpx2.Response) -> Any:
        response.raise_for_status()
        return response.json()

    def say(self, message: str) -> Turn:
        turn = Turn(message)
        started = time.perf_counter()
        body = {"conversation_id": self._conversation_id, "message": message}
        with self._http.stream("POST", "/agent/chat", headers=self._headers, json=body) as response:
            response.raise_for_status()
            name = ""
            for line in response.iter_lines():
                if line.startswith("event: "):
                    name = line.removeprefix("event: ")
                elif line.startswith("data: "):
                    self._record(turn, name, json.loads(line.removeprefix("data: ")))
        turn.seconds = round(time.perf_counter() - started, 2)
        return turn

    def _record(self, turn: Turn, name: str, data: dict[str, Any]) -> None:
        if name == "conversation":
            self._conversation_id = data["id"]
        elif name == "text":
            turn.reply += data["text"]
        elif name == "text_reset":
            turn.reply = ""
        elif name == "tool_start":
            turn.tools.append({"name": data["name"], "arguments": data["arguments"]})
        elif name == "tool_end" and not data["ok"]:
            turn.tools[-1]["refused"] = data["result"]["error"]["code"]
        elif name in {"cart", "preview", "order"}:
            getattr(turn, f"{name}s").append(data)
        elif name == "error":
            turn.errors.append(data["code"])
        elif name == "done":
            turn.usage = data["usage"]

    def saved_orders(self) -> list[dict[str, Any]]:
        """From the Commerce API, so a wrong claim in the chat cannot fool the scorer."""
        orders: list[dict[str, Any]] = self._ok(self._http.get("/api/orders", headers=self._headers))
        return orders
