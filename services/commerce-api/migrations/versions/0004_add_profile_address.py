"""add profile address"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("profiles", sa.Column("address", sa.String(length=160), nullable=True))
    # Room for the address plus the city.
    op.alter_column("orders", "delivery_address", type_=sa.String(length=250))


def downgrade() -> None:
    op.alter_column("orders", "delivery_address", type_=sa.String(length=200))
    op.drop_column("profiles", "address")
