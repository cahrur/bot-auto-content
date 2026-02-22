"""OAuth Token model — encrypted Facebook Page access tokens."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OAuthToken(Base):
    __tablename__ = "oauth_tokens"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    facebook_page_id: Mapped[int] = mapped_column(
        ForeignKey("facebook_pages.id"), nullable=False
    )
    encrypted_access_token: Mapped[str] = mapped_column(Text, nullable=False)
    token_type: Mapped[str] = mapped_column(
        String(50), default="page_access_token", nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    scopes: Mapped[str] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    facebook_page = relationship("FacebookPage", back_populates="oauth_tokens", lazy="selectin")

    @property
    def is_expired(self) -> bool:
        """Check if the token is expired."""
        if self.expires_at is None:
            return False  # Long-lived tokens without explicit expiry
        return datetime.now(timezone.utc) >= self.expires_at

    def __repr__(self) -> str:
        return f"<OAuthToken id={self.id} page_id={self.facebook_page_id} expired={self.is_expired}>"
