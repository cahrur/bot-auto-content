"""Celery task — periodically fetch post insights from Facebook Graph API."""

import structlog
from celery import shared_task
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.draft_post import DraftPost
from app.models.publish_log import PublishLog
from app.models.oauth_token import OAuthToken
from app.models.post_insight import PostInsight
from app.security import decrypt_token
from app.services.insights_service import InsightsService

import asyncio

logger = structlog.get_logger()
settings = get_settings()


def _get_sync_engine():
    url = (
        f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}"
        f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/{settings.MYSQL_DATABASE}"
        "?charset=utf8mb4"
    )
    return create_engine(url, pool_pre_ping=True)


@shared_task(name="fetch_insights", bind=True, max_retries=2)
def fetch_insights_task(self):
    """Fetch insights for all published posts (runs every 6 hours via beat)."""
    engine = _get_sync_engine()
    service = InsightsService(api_version=settings.FB_GRAPH_API_VERSION)

    with Session(engine) as db:
        # Get all published drafts that have a facebook_post_id in publish_logs
        published = db.execute(
            select(DraftPost, PublishLog)
            .join(PublishLog, PublishLog.draft_post_id == DraftPost.id)
            .where(DraftPost.status == "published")
            .where(PublishLog.fb_post_id.isnot(None))
        ).all()

        if not published:
            logger.info("no_published_posts_to_fetch_insights")
            return {"fetched": 0}

        fetched = 0
        for draft, pub_log in published:
            try:
                # Get page token
                token_row = db.execute(
                    select(OAuthToken).where(OAuthToken.page_id == draft.page_id)
                ).scalar_one_or_none()

                if not token_row:
                    continue

                page_token = decrypt_token(token_row.encrypted_access_token)

                # Fetch insights from Graph API
                metrics = asyncio.get_event_loop().run_until_complete(
                    service.get_post_insights(pub_log.fb_post_id, page_token)
                )

                engagement_rate = InsightsService.calculate_engagement_rate(metrics)
                performance_score = InsightsService.calculate_performance_score(metrics)

                # Upsert insight
                existing = db.execute(
                    select(PostInsight).where(PostInsight.draft_post_id == draft.id)
                ).scalar_one_or_none()

                if existing:
                    for key, val in metrics.items():
                        setattr(existing, key, val)
                    existing.engagement_rate = engagement_rate
                    existing.performance_score = performance_score
                    existing.raw_data = metrics
                else:
                    insight = PostInsight(
                        draft_post_id=draft.id,
                        facebook_post_id=pub_log.fb_post_id,
                        page_id=draft.page_id,
                        engagement_rate=engagement_rate,
                        performance_score=performance_score,
                        raw_data=metrics,
                        **metrics,
                    )
                    db.add(insight)

                fetched += 1
                db.commit()

            except Exception as e:
                logger.error("insight_fetch_error", draft_id=draft.id, error=str(e))
                db.rollback()

    logger.info("insights_fetched", count=fetched)
    return {"fetched": fetched}
