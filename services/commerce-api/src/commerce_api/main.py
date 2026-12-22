"""Commerce API application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from commerce_api.api import accounts, catalogue, orders
from commerce_api.config import Settings, get_settings
from commerce_api.db.session import build_engine
from commerce_api.errors import install_error_handlers
from commerce_api.rate_limit import RateLimiter


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings or get_settings()
        app.state.rate_limiter = RateLimiter()
        engine = build_engine(app.state.settings.database_url.get_secret_value())
        app.state.session_factory = sessionmaker(engine, expire_on_commit=False)
        yield
        engine.dispose()

    app = FastAPI(title="Twiggy Commerce API", version="0.1.0", lifespan=lifespan)
    install_error_handlers(app)
    for module in (accounts, catalogue, orders):
        app.include_router(module.router)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        # Does not query the database: uptime checks would keep Neon awake and
        # use up its free monthly compute.
        return {"status": "ok"}

    return app


app = create_app()
