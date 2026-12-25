"""add career_attempt_evidence

Revision ID: 6b1000000001
Revises: a146bf80dc3a
Create Date: 2026-12-25 18:30:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "6b1000000001"
down_revision: Union[str, None] = "a146bf80dc3a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "career_attempt_evidence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("attempt_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_id", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=240), nullable=False),
        sa.Column("linked_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["attempt_id"], ["scenario_attempts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", "source_type", "source_id", name="uq_career_attempt_ev_link"),
    )
    op.create_index("ix_career_attempt_evidence_attempt_id", "career_attempt_evidence", ["attempt_id"], unique=False)
    op.create_index("ix_career_attempt_evidence_user_id", "career_attempt_evidence", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_career_attempt_evidence_user_id", table_name="career_attempt_evidence")
    op.drop_index("ix_career_attempt_evidence_attempt_id", table_name="career_attempt_evidence")
    op.drop_table("career_attempt_evidence")
