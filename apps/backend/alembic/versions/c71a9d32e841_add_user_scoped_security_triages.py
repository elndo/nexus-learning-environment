"""Add persisted user-scoped security triage snapshots.

Revision ID: c71a9d32e841
Revises: b0b908598ce7
Create Date: 2026-12-23
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c71a9d32e841"
down_revision: Union[str, None] = "b0b908598ce7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "security_triages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("dataset_code", sa.String(length=80), nullable=False),
        sa.Column("dataset_version", sa.String(length=32), nullable=False),
        sa.Column("alert_id", sa.String(length=120), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("alert_snapshot_json", sa.Text(), nullable=False),
        sa.Column("evidence_events_json", sa.Text(), nullable=False),
        sa.Column("analyst_assessment", sa.String(length=32), nullable=False),
        sa.Column("mitre_assessment", sa.String(length=32), nullable=False),
        sa.Column("analyst_notes", sa.Text(), nullable=False),
        sa.Column("scope_acknowledged", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_security_triages_user_id", "security_triages", ["user_id"])
    op.create_index("ix_security_triages_alert_id", "security_triages", ["alert_id"])
    op.create_index("ix_security_triages_created_at", "security_triages", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_security_triages_created_at", table_name="security_triages")
    op.drop_index("ix_security_triages_alert_id", table_name="security_triages")
    op.drop_index("ix_security_triages_user_id", table_name="security_triages")
    op.drop_table("security_triages")
