"""scoped identifier uniqueness

Revision ID: 20260915_0002
Revises: 20260915_0001
Create Date: 2026-09-15
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20260915_0002"
down_revision: str | Sequence[str] | None = "20260915_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("entity_identifiers") as batch_op:
        batch_op.drop_constraint("uq_identifier", type_="unique")
        batch_op.create_unique_constraint(
            "uq_entity_identifier",
            ["entity_id", "scheme", "value", "jurisdiction"],
        )


def downgrade() -> None:
    with op.batch_alter_table("entity_identifiers") as batch_op:
        batch_op.drop_constraint("uq_entity_identifier", type_="unique")
        batch_op.create_unique_constraint(
            "uq_identifier",
            ["scheme", "value", "jurisdiction"],
        )
