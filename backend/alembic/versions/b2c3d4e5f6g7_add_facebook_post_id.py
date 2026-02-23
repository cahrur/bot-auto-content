"""Add facebook_post_id to draft_posts table.

Revision ID: b2c3d4e5f6g7
Revises: a1b2c3d4e5f6
Create Date: 2026-02-23 14:50:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "b2c3d4e5f6g7"
down_revision = "a1b2c3d4e5f6"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "draft_posts",
        sa.Column("facebook_post_id", sa.String(length=255), nullable=True),
    )
    op.create_index(
        "ix_draft_posts_facebook_post_id",
        "draft_posts",
        ["facebook_post_id"],
    )


def downgrade():
    op.drop_index("ix_draft_posts_facebook_post_id", table_name="draft_posts")
    op.drop_column("draft_posts", "facebook_post_id")
