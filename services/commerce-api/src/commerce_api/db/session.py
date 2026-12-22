"""Engine creation."""

from sqlalchemy import Engine, create_engine


def build_engine(database_url: str) -> Engine:
    return create_engine(
        database_url,
        # Neon suspends when idle and drops connections, so test each one before use.
        pool_pre_ping=True,
        # Neon's pooler may switch server connections between transactions, which
        # breaks server-side prepared statements.
        connect_args={"prepare_threshold": None},
    )
