"""Container entry point: update the database, then serve."""

import os

import uvicorn
from alembic import command
from alembic.config import Config

if __name__ == "__main__":
    for service in ("commerce-api", "genie-agent"):
        command.upgrade(Config(f"services/{service}/alembic.ini"), "head")
    port = os.environ.get("PORT", "8000")
    # The MCP server calls the Commerce API over HTTP, inside this same container.
    os.environ.setdefault("COMMERCE_API_URL", f"http://127.0.0.1:{port}")
    uvicorn.run(
        "deploy.app:app",
        host="0.0.0.0",  # noqa: S104  (a container must accept outside connections)
        port=int(port),
        # One process, because rate limits are counted in memory.
        workers=1,
        # Must outlast the idle time of every client, or a request can arrive just as the
        # connection closes. Our own HTTP clients drop idle connections after 5 seconds.
        timeout_keep_alive=75,
        # Live tracking streams would otherwise hold up a restart.
        timeout_graceful_shutdown=20,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
