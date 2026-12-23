"""Add explicit learning and assessment metadata to labs.

Revision ID: a146bf80dc3a
Revises: 39d6d866c350
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a146bf80dc3a"
down_revision: Union[str, None] = "39d6d866c350"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("labs", sa.Column("objectives_json", sa.Text(), server_default="[]", nullable=False))
    op.add_column("labs", sa.Column("starting_configuration_json", sa.Text(), server_default="[]", nullable=False))
    op.add_column("labs", sa.Column("evidence_requirements_json", sa.Text(), server_default="[]", nullable=False))
    op.add_column("labs", sa.Column("verification_json", sa.Text(), server_default="[]", nullable=False))
    op.add_column("labs", sa.Column("references_json", sa.Text(), server_default="[]", nullable=False))


def downgrade() -> None:
    op.drop_column("labs", "references_json")
    op.drop_column("labs", "verification_json")
    op.drop_column("labs", "evidence_requirements_json")
    op.drop_column("labs", "starting_configuration_json")
    op.drop_column("labs", "objectives_json")
