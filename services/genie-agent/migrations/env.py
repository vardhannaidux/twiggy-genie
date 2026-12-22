"""Alembic environment for the agent's own schema, separate from the Commerce API's."""

from alembic import context
from genie_agent.config import AgentSettings
from genie_agent.store import SCHEMA, Base
from sqlalchemy import create_engine, text

engine = create_engine(
    AgentSettings().database_url.get_secret_value(), connect_args={"prepare_threshold": None}
)
with engine.begin() as connection:
    # The version table lives in this schema, so it must exist before any migration.
    connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
    context.configure(connection=connection, target_metadata=Base.metadata, version_table_schema=SCHEMA)
    context.run_migrations()
engine.dispose()
