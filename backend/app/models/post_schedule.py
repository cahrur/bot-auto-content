"""Post Schedule model — scheduling layer between draft and publish."""

import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ScheduleStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    QUEUED = "queued"
    PUBLISHED = "published"
    CANCELLED = "cancelled"
    FAILED = "failed"


class PostSchedule(Base):
    __tablename__ = "post_schedules"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    draft_id: Mapped[int] = mapped_column(ForeignKey("draft_posts.id"), nullable=False)
    publish_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    timezone: Mapped[str] = mapped_column(String(50), default="Asia/Jakarta", nullable=False)
    max_per_day: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    spacing_min_minutes: Mapped[int] = mapped_column(Integer, default=240, nullable=False)
    status: Mapped[ScheduleStatus] = mapped_column(
        Enum(ScheduleStatus), default=ScheduleStatus.SCHEDULED, nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    draft_post = relationship("DraftPost", back_populates="schedules", lazy="selectin")
    publish_jobs = relationship("PublishJob", back_populates="schedule", lazy="selectin")

    def __repr__(self) -> str:
        return f"<PostSchedule id={self.id} publish_at={self.publish_at} status={self.status}>"
