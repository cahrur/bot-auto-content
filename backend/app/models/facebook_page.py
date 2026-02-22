"""Facebook Page model."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class FacebookPage(Base):
    __tablename__ = "facebook_pages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    page_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    page_name: Mapped[str] = mapped_column(String(255), nullable=False)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    workspace = relationship("Workspace", back_populates="facebook_pages", lazy="selectin")
    oauth_tokens = relationship("OAuthToken", back_populates="facebook_page", lazy="selectin")
    draft_posts = relationship("DraftPost", back_populates="facebook_page", lazy="selectin")

    def __repr__(self) -> str:
        return f"<FacebookPage id={self.id} page_id={self.page_id} name={self.page_name}>"
