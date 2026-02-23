"""Add is_active to content_rules table.

Revision ID: c3d4e5f6g7h8
Revises: b2c3d4e5f6g7
Create Date: 2026-02-23 17:15:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "c3d4e5f6g7h8"
down_revision = "b2c3d4e5f6g7"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "content_rules",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
    )
    op.create_index("ix_content_rules_is_active", "content_rules", ["is_active"])


def downgrade():
    op.drop_index("ix_content_rules_is_active", table_name="content_rules")
    op.drop_column("content_rules", "is_active")
