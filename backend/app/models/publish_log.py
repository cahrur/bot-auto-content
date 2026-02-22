"""Publish Log model — audit trail for Graph API requests."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PublishLog(Base):
    __tablename__ = "publish_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("publish_jobs.id"), nullable=False)
    fb_post_id: Mapped[str] = mapped_column(String(255), nullable=True)
    request_payload_json: Mapped[dict] = mapped_column(JSON, nullable=True)
    response_json: Mapped[dict] = mapped_column(JSON, nullable=True)
    http_status: Mapped[int] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    job = relationship("PublishJob", back_populates="publish_logs", lazy="selectin")

    def __repr__(self) -> str:
        return f"<PublishLog id={self.id} fb_post_id={self.fb_post_id} http={self.http_status}>"
