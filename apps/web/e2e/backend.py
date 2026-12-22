"""The real backend for browser tests: real API, MCP server and PostgreSQL. Only the AI is scripted.

Run from the repository root: uv run python apps/web/e2e/backend.py
It keeps its own database in .cache/web-postgres and never reads DATABASE_URL. To run a second
one beside it, set PORT and E2E_DATABASE (another folder), and API_URL for the build and tests.
"""

import json
import os
import re
import sys
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pixeltable_pgserver
import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy import make_url

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

PORT = int(os.environ.get("PORT", "8010"))

from genie_agent.llm.base import (  # noqa: E402
    AssistantMessage,
    Prompt,
    Reply,
    TextDelta,
    ToolCall,
    ToolMessage,
    Usage,
    UserMessage,
)


class KeywordModel:
    """Turns simple phrases into tool calls. It only uses what the tools return."""

    count = 0

    def call(self, name: str, **arguments: Any) -> list[ToolCall]:
        KeywordModel.count += 1
        return [ToolCall(id=f"call-{KeywordModel.count}", name=name, arguments=arguments)]

    def decide(self, prompt: Prompt) -> str | list[ToolCall]:
        last = next(
            i for i in range(len(prompt.messages) - 1, -1, -1) if isinstance(prompt.messages[i], UserMessage)
        )
        text = prompt.messages[last].text.lower()
        done = [m for m in prompt.messages[last:] if isinstance(m, ToolMessage)]
        if done and "error" in done[-1].result:
            return f"That did not work: {done[-1].result['error']['message']}"
        if "track" in text or "cancel" in text:
            order = re.search(r"ord_[0-9a-f]+", prompt.system)
            if not order:
                return "You have no order in this chat yet."
            if done:
                return "Here is your order."
            return self.call("cancel_order" if "cancel" in text else "track_order", order_id=order[0])
        if "checkout" in text or "preview" in text:
            return self.call("preview_order")
        if "break" in text:
            raise RuntimeError("Planned failure")
        amount = re.search(r"\b(\d+) (?:x|of)\b", text)
        words = [w for w in ("biryani", "dosa", "paneer", "noodles", "momos", "salad") if w in text]
        if not words:
            return "What are you in the mood for? Name a dish, a cuisine or a price."
        if not done:
            return self.call("search_restaurants", query=words[0], limit=3)
        if "order" not in text and "add" not in text:
            found = done[-1].result["restaurants"]
            return (
                f"I found {len(found)} good places. Which one sounds right?" if found else "Nothing matched."
            )
        if len(done) == 1:
            dish = done[0].result["restaurants"][0]["dishes"][0]
            return self.call(
                "add_to_cart", dish_id=dish["id"], quantity=int(amount[1]) if amount else 1, mode="set"
            )
        if len(done) == 2 and "order" in text:
            return self.call("preview_order")
        return "Added to your cart."

    async def stream(self, prompt: Prompt) -> AsyncIterator[TextDelta | Reply]:
        import asyncio

        step = self.decide(prompt)
        message = AssistantMessage(model="keyword")
        if isinstance(step, str):
            message.text = step
            for word in re.findall(r"\S+\s*", step):
                await asyncio.sleep(0.03)
                yield TextDelta(word)
        else:
            await asyncio.sleep(0.2)
            message.tool_calls = step
        yield Reply(message, Usage("keyword", len(json.dumps(prompt.system)) // 4, 10))


def main() -> None:
    data = ROOT / os.environ.get("E2E_DATABASE", ".cache/web-postgres")
    data.mkdir(parents=True, exist_ok=True)
    server = pixeltable_pgserver.get_server(data, cleanup_mode="stop")
    url = make_url(server.get_uri()).render_as_string(hide_password=False)
    base = f"http://127.0.0.1:{PORT}"
    os.environ |= {"DATABASE_URL": url, "COMMERCE_API_URL": base, "LOGIN_LIMIT": "1000"}

    from commerce_api.config import Settings
    from commerce_api.db.session import build_engine
    from commerce_api.seed import seed

    for service in ("commerce-api", "genie-agent"):
        command.upgrade(Config(f"services/{service}/alembic.ini"), "head")
    engine = build_engine(Settings().database_url.get_secret_value())
    seed(engine, ROOT / "dataset/original/twiggy_genie_v1")
    engine.dispose()

    from deploy.app import create_app

    # USE_REAL_AI=1 keeps the test database but talks to Gemini.
    model = None if os.environ.get("USE_REAL_AI") else KeywordModel()
    uvicorn.run(create_app(model), host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
