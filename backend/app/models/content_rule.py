"""Content Rule model — brand DNA (voice, tone, constraints)."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ContentRule(Base):
    __tablename__ = "content_rules"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    brand_voice: Mapped[str] = mapped_column(Text, nullable=True)
    tone: Mapped[str] = mapped_column(String(50), default="professional", nullable=False)
    products_description: Mapped[str] = mapped_column(Text, nullable=True)
    target_persona: Mapped[str] = mapped_column(Text, nullable=True)
    pain_points: Mapped[str] = mapped_column(Text, nullable=True)
    posting_goal: Mapped[str] = mapped_column(
        String(50), default="engagement", nullable=False
    )  # awareness, lead, sales, engagement
    banned_words: Mapped[dict] = mapped_column(JSON, default=list, nullable=False)
    cta_format: Mapped[str] = mapped_column(String(255), nullable=True)
    max_caption_length: Mapped[int] = mapped_column(Integer, default=2000, nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="id", nullable=False)
    content_style: Mapped[str] = mapped_column(
        String(50), default="storytelling", nullable=False
    )  # storytelling, tips_listicle, question, controversial, motivation, behind_the_scene
    hook_template: Mapped[str] = mapped_column(Text, nullable=True)  # 1 hook per line
    engagement_cta: Mapped[str] = mapped_column(Text, nullable=True)  # 1 CTA per line
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    workspace = relationship("Workspace", back_populates="content_rules", lazy="selectin")

    def __repr__(self) -> str:
        return f"<ContentRule id={self.id} workspace_id={self.workspace_id} tone={self.tone}>"
