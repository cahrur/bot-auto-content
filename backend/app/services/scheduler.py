"""
Background Scheduler — checks for due schedules and publishes to Facebook.

Runs as an asyncio background task inside the FastAPI process.
Checks every 60 seconds for schedules where publish_at <= now and status = scheduled.
"""

import asyncio
from datetime import datetime, timezone

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session as async_session_factory
from app.helpers.settings_reader import get_fb_settings
from app.models.draft_post import DraftPost, DraftStatus
from app.models.facebook_page import FacebookPage
from app.models.oauth_token import OAuthToken
from app.models.post_insight import PostInsight
from app.models.post_schedule import PostSchedule, ScheduleStatus
from app.security import decrypt_token
from app.services.facebook_service import FacebookService
from app.services.insights_service import InsightsService

logger = structlog.get_logger()

CHECK_INTERVAL_SECONDS = 60  # Check every minute
INSIGHTS_INTERVAL_SECONDS = 6 * 60 * 60  # Fetch insights every 6 hours


async def publish_single_schedule(schedule: PostSchedule, db: AsyncSession) -> bool:
    """Publish a single scheduled post to Facebook. Returns True on success."""
    try:
        # Mark as queued
        schedule.status = ScheduleStatus.QUEUED
        await db.flush()

        # Get the draft
        result = await db.execute(select(DraftPost).where(DraftPost.id == schedule.draft_id))
        draft = result.scalar_one_or_none()
        if not draft:
            logger.error("scheduler_draft_not_found", draft_id=schedule.draft_id)
            schedule.status = ScheduleStatus.FAILED
            return False

        # Get the Facebook page
        result = await db.execute(select(FacebookPage).where(FacebookPage.id == draft.page_id))
        fb_page = result.scalar_one_or_none()
        if not fb_page:
            logger.error("scheduler_page_not_found", page_id=draft.page_id)
            schedule.status = ScheduleStatus.FAILED
            draft.status = DraftStatus.FAILED
            return False

        # Get the page access token
        result = await db.execute(
            select(OAuthToken)
            .where(OAuthToken.facebook_page_id == fb_page.id)
            .order_by(OAuthToken.created_at.desc())
        )
        token_record = result.scalar_one_or_none()
        if not token_record:
            logger.error("scheduler_no_token", page_id=fb_page.id)
            schedule.status = ScheduleStatus.FAILED
            draft.status = DraftStatus.FAILED
            return False

        # Decrypt the page token
        page_token = decrypt_token(token_record.encrypted_access_token)

        # Get FB settings for graph version
        fb_cfg = await get_fb_settings(db)

        # Create Facebook service
        fb = FacebookService(
            app_id=fb_cfg["app_id"],
            app_secret=fb_cfg["app_secret"],
            redirect_uri=fb_cfg["redirect_uri"],
            graph_version=fb_cfg["graph_version"],
        )

        # Publish to Facebook
        if draft.link:
            result_data = await fb.publish_link_post(
                page_id=fb_page.page_id,
                page_token=page_token,
                message=draft.message,
                link=draft.link,
            )
        else:
            result_data = await fb.publish_text_post(
                page_id=fb_page.page_id,
                page_token=page_token,
                message=draft.message,
            )

        # Success!
        fb_post_id = result_data.get("fb_post_id")
        schedule.status = ScheduleStatus.PUBLISHED
        draft.status = DraftStatus.PUBLISHED
        draft.facebook_post_id = fb_post_id

        # Create initial PostInsight record for tracking
        if fb_post_id:
            insight = PostInsight(
                draft_post_id=draft.id,
                facebook_post_id=fb_post_id,
                page_id=draft.page_id,
            )
            db.add(insight)

        logger.info(
            "scheduler_published",
            schedule_id=schedule.id,
            draft_id=draft.id,
            fb_post_id=fb_post_id,
        )
        return True

    except Exception as e:
        logger.error(
            "scheduler_publish_failed",
            schedule_id=schedule.id,
            error=str(e),
        )
        schedule.status = ScheduleStatus.FAILED
        # Try to mark draft as failed too
        try:
            result = await db.execute(select(DraftPost).where(DraftPost.id == schedule.draft_id))
            draft = result.scalar_one_or_none()
            if draft:
                draft.status = DraftStatus.FAILED
        except Exception:
            pass
        return False


async def check_and_publish():
    """Check for due schedules and publish them."""
    async with async_session_factory() as db:
        try:
            now = datetime.now(timezone.utc)

            # Find all scheduled posts that are due
            result = await db.execute(
                select(PostSchedule)
                .where(PostSchedule.status == ScheduleStatus.SCHEDULED)
                .where(PostSchedule.publish_at <= now)
                .order_by(PostSchedule.publish_at.asc())
            )
            due_schedules = result.scalars().all()

            if due_schedules:
                logger.info("scheduler_found_due", count=len(due_schedules))

            for schedule in due_schedules:
                await publish_single_schedule(schedule, db)

            await db.commit()

        except Exception as e:
            logger.error("scheduler_check_error", error=str(e))
            await db.rollback()


async def fetch_all_insights():
    """Fetch updated insights for all published posts with a facebook_post_id."""
    async with async_session_factory() as db:
        try:
            # Find all PostInsight records that have a facebook_post_id
            result = await db.execute(
                select(PostInsight, DraftPost.page_id)
                .join(DraftPost, DraftPost.id == PostInsight.draft_post_id)
                .where(PostInsight.facebook_post_id.isnot(None))
            )
            rows = result.all()

            if not rows:
                return

            logger.info("insights_fetch_starting", count=len(rows))

            fb_cfg = await get_fb_settings(db)
            service = InsightsService(api_version=fb_cfg.get("graph_version", "v21.0"))

            fetched = 0
            for insight, page_id in rows:
                try:
                    # Get page token
                    token_result = await db.execute(
                        select(OAuthToken)
                        .where(OAuthToken.facebook_page_id == page_id)
                        .order_by(OAuthToken.created_at.desc())
                    )
                    token_record = token_result.scalar_one_or_none()
                    if not token_record:
                        continue

                    page_token = decrypt_token(token_record.encrypted_access_token)

                    # Fetch metrics from Facebook
                    metrics = await service.get_post_insights(
                        insight.facebook_post_id, page_token
                    )

                    # Update insight record
                    for key, val in metrics.items():
                        if hasattr(insight, key):
                            setattr(insight, key, val)

                    insight.engagement_rate = InsightsService.calculate_engagement_rate(metrics)
                    insight.performance_score = InsightsService.calculate_performance_score(metrics)
                    insight.raw_data = metrics
                    fetched += 1

                except Exception as e:
                    logger.warning(
                        "insight_fetch_error",
                        insight_id=insight.id,
                        error=str(e),
                    )

            await db.commit()
            logger.info("insights_fetched", count=fetched)

        except Exception as e:
            logger.error("insights_fetch_loop_error", error=str(e))
            await db.rollback()


async def insights_loop():
    """Background loop — fetch insights every INSIGHTS_INTERVAL_SECONDS."""
    logger.info("insights_loop_started", interval_hours=INSIGHTS_INTERVAL_SECONDS // 3600)

    # Wait 5 minutes before first fetch (let the app stabilize)
    await asyncio.sleep(300)

    while True:
        try:
            await fetch_all_insights()
        except Exception as e:
            logger.error("insights_loop_error", error=str(e))

        await asyncio.sleep(INSIGHTS_INTERVAL_SECONDS)


async def scheduler_loop():
    """Main scheduler loop — runs forever, checking every CHECK_INTERVAL_SECONDS."""
    logger.info("scheduler_started", interval_seconds=CHECK_INTERVAL_SECONDS)

    while True:
        try:
            await check_and_publish()
        except Exception as e:
            logger.error("scheduler_loop_error", error=str(e))

        await asyncio.sleep(CHECK_INTERVAL_SECONDS)
