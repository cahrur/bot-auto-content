"""Add engagement fields to content_rules.

Revision ID: a1b2c3d4e5f6
Revises: 05e6241956e6
Create Date: 2026-02-23 12:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "05e6241956e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("content_rules", sa.Column("content_style", sa.String(50), nullable=False, server_default="storytelling"))
    op.add_column("content_rules", sa.Column("hook_template", sa.Text(), nullable=True))
    op.add_column("content_rules", sa.Column("engagement_cta", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("content_rules", "engagement_cta")
    op.drop_column("content_rules", "hook_template")
    op.drop_column("content_rules", "content_style")
