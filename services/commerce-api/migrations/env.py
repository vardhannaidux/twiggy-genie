"""Alembic environment. The database URL comes from settings, never from alembic.ini."""

from logging.config import fileConfig

from alembic import context
from commerce_api.config import get_settings
from commerce_api.db import models  # noqa: F401  (registers tables on Base.metadata)
from commerce_api.db.base import Base
from commerce_api.db.session import build_engine

if context.config.config_file_name:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

engine = build_engine(get_settings().database_url.get_secret_value())
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
# Otherwise the pooled connection stays open for the life of the calling process.
engine.dispose()
