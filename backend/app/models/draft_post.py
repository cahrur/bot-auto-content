"""Draft Post model — AI-generated content awaiting approval/scheduling."""

import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DraftStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"


class DraftPost(Base):
    __tablename__ = "draft_posts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    page_id: Mapped[int] = mapped_column(ForeignKey("facebook_pages.id"), nullable=False)
    status: Mapped[DraftStatus] = mapped_column(
        Enum(DraftStatus), default=DraftStatus.DRAFT, nullable=False, index=True
    )
    message: Mapped[str] = mapped_column(Text, nullable=False)
    link: Mapped[str] = mapped_column(String(2048), nullable=True)
    hashtags_json: Mapped[dict] = mapped_column(JSON, default=list, nullable=False)
    assets_json: Mapped[dict] = mapped_column(JSON, default=list, nullable=False)
    ai_metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    facebook_post_id: Mapped[str] = mapped_column(String(255), nullable=True, index=True)
    dedup_hash: Mapped[str] = mapped_column(String(64), nullable=True, index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    workspace = relationship("Workspace", back_populates="draft_posts", lazy="selectin")
    facebook_page = relationship("FacebookPage", back_populates="draft_posts", lazy="selectin")
    created_by_user = relationship("User", back_populates="draft_posts", lazy="selectin")
    schedules = relationship("PostSchedule", back_populates="draft_post", lazy="selectin")

    def __repr__(self) -> str:
        return f"<DraftPost id={self.id} status={self.status}>"
