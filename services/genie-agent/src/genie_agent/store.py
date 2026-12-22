"""Saves conversations, in the agent's own database schema."""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Engine, MetaData, Uuid, func, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from genie_agent.state import ConversationState

SCHEMA = "agent"


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA, naming_convention={"pk": "pk_%(table_name)s"})


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    # No foreign key: users belong to the Commerce API, which may move elsewhere.
    user_id: Mapped[UUID] = mapped_column(Uuid)
    state: Mapped[dict[str, Any]] = mapped_column(JSONB)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ConversationStore:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def create(self, user_id: UUID) -> UUID:
        conversation = Conversation(
            id=uuid4(), user_id=user_id, state=ConversationState().model_dump(mode="json")
        )
        with Session(self._engine, expire_on_commit=False) as session, session.begin():
            session.add(conversation)
        return conversation.id

    def load(self, conversation_id: UUID, user_id: UUID) -> ConversationState | None:
        """None if it does not exist or belongs to somebody else."""
        query = select(Conversation.state).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id
        )
        with Session(self._engine) as session:
            state = session.scalar(query)
        return ConversationState.model_validate(state) if state is not None else None

    def save(self, conversation_id: UUID, state: ConversationState) -> None:
        with Session(self._engine) as session, session.begin():
            session.execute(
                update(Conversation)
                .where(Conversation.id == conversation_id)
                .values(state=state.model_dump(mode="json"))
            )
