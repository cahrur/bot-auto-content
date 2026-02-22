"""PostInsight model — stores Facebook post metrics (impressions, reach, engagement)."""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, JSON, func, BigInteger

from app.database import Base


class PostInsight(Base):
    __tablename__ = "post_insights"

    id = Column(Integer, primary_key=True, autoincrement=True)
    draft_post_id = Column(Integer, ForeignKey("draft_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    facebook_post_id = Column(String(100), nullable=True, index=True)
    page_id = Column(Integer, ForeignKey("facebook_pages.id", ondelete="SET NULL"), nullable=True)

    # Core metrics
    impressions = Column(BigInteger, default=0)
    reach = Column(BigInteger, default=0)
    engaged_users = Column(BigInteger, default=0)
    clicks = Column(BigInteger, default=0)
    shares = Column(BigInteger, default=0)
    comments = Column(BigInteger, default=0)
    reactions_total = Column(BigInteger, default=0)

    # Reactions breakdown
    reactions_like = Column(Integer, default=0)
    reactions_love = Column(Integer, default=0)
    reactions_haha = Column(Integer, default=0)
    reactions_wow = Column(Integer, default=0)
    reactions_sad = Column(Integer, default=0)
    reactions_angry = Column(Integer, default=0)

    # Calculated score for ranking
    engagement_rate = Column(Float, default=0.0)  # (engaged_users / reach) * 100
    performance_score = Column(Float, default=0.0)  # weighted composite score

    # Raw API response for future use
    raw_data = Column(JSON, nullable=True)

    fetched_at = Column(DateTime, server_default=func.now())
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
