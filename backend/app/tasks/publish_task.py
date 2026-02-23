"""
Publish Task — Celery worker task to publish a draft to Facebook via Graph API.

- Idempotency check before publish
- Auto-retry with exponential backoff (1m, 5m, 15m, 60m, max 5x)
- Token decryption
- Publish log creation
- Dead-letter on max retry exceeded
"""

import asyncio
import time
from datetime import datetime, timezone

import httpx
import structlog
from celery import Task

from app.celery_app import celery_app
from app.database import async_session
from app.models.draft_post import DraftPost, DraftStatus
from app.models.facebook_page import FacebookPage
from app.models.oauth_token import OAuthToken
from app.models.post_schedule import PostSchedule, ScheduleStatus
from app.models.post_insight import PostInsight
from app.models.publish_job import JobStatus, PublishJob
from app.models.publish_log import PublishLog
from app.security import decrypt_token, redact_token
from app.services.facebook_service import FacebookService

logger = structlog.get_logger()

from sqlalchemy import select


class PublishBaseTask(Task):
    """Base task class with retry configuration."""

    autoretry_for = (httpx.HTTPStatusError, httpx.ConnectError, httpx.TimeoutException)
    max_retries = 5
    retry_backoff = True          # Exponential backoff: 1s, 2s, 4s, 8s, ...
    retry_backoff_max = 3600      # Max 1 hour between retries
    retry_jitter = True           # Add randomness to prevent thundering herd


async def _publish(job_id: int) -> dict:
    """Async core: decrypt token, publish to FB, log result."""
    async with async_session() as session:
        # Load job
        result = await session.execute(select(PublishJob).where(PublishJob.id == job_id))
        job = result.scalar_one_or_none()
        if not job:
            raise ValueError(f"Job {job_id} not found")

        # Idempotency check
        if job.status in (JobStatus.COMPLETED, JobStatus.DEAD_LETTER):
            logger.info("job_already_processed", job_id=job_id, status=job.status.value)
            return {"status": "already_processed"}

        # Mark as processing
        job.status = JobStatus.PROCESSING
        job.attempt_count += 1
        await session.flush()

        # Load schedule + draft + page
        sched_result = await session.execute(
            select(PostSchedule).where(PostSchedule.id == job.schedule_id)
        )
        schedule = sched_result.scalar_one_or_none()
        if not schedule:
            raise ValueError(f"Schedule {job.schedule_id} not found")

        draft_result = await session.execute(
            select(DraftPost).where(DraftPost.id == schedule.draft_id)
        )
        draft = draft_result.scalar_one_or_none()
        if not draft:
            raise ValueError(f"Draft {schedule.draft_id} not found")

        page_result = await session.execute(
            select(FacebookPage).where(FacebookPage.id == draft.page_id)
        )
        page = page_result.scalar_one_or_none()
        if not page:
            raise ValueError(f"Page {draft.page_id} not found")

        # Get latest token
        token_result = await session.execute(
            select(OAuthToken)
            .where(OAuthToken.facebook_page_id == page.id)
            .order_by(OAuthToken.created_at.desc())
        )
        token_record = token_result.scalar_one_or_none()
        if not token_record:
            job.status = JobStatus.FAILED_REQUIRES_REAUTH
            job.last_error = "No OAuth token found for page"
            await session.commit()
            raise ValueError("No OAuth token found — requires re-auth")

        # Check token expiry
        if token_record.is_expired:
            job.status = JobStatus.FAILED_REQUIRES_REAUTH
            job.last_error = "OAuth token expired"
            await session.commit()
            raise ValueError("Token expired — requires re-auth")

        # Decrypt token
        page_token = decrypt_token(token_record.encrypted_access_token)

        # Build message
        message = draft.message
        if draft.hashtags_json:
            hashtags = " ".join(f"#{h}" for h in draft.hashtags_json)
            message = f"{message}\n\n{hashtags}"

        # Publish
        fb = FacebookService()
        start_time = time.perf_counter()

        try:
            if draft.link:
                publish_result = await fb.publish_link_post(
                    page.page_id, page_token, message, draft.link
                )
            else:
                publish_result = await fb.publish_text_post(
                    page.page_id, page_token, message
                )

            latency_ms = round((time.perf_counter() - start_time) * 1000)

            # Create publish log
            log = PublishLog(
                job_id=job.id,
                fb_post_id=publish_result["fb_post_id"],
                request_payload_json={
                    "page_id": page.page_id,
                    "message_preview": message[:100] + "..." if len(message) > 100 else message,
                    "has_link": bool(draft.link),
                    "token": redact_token(page_token),
                },
                response_json=publish_result["response"],
                http_status=publish_result["http_status"],
                latency_ms=latency_ms,
            )
            session.add(log)

            # Update statuses
            job.status = JobStatus.COMPLETED
            schedule.status = ScheduleStatus.PUBLISHED
            draft.status = DraftStatus.PUBLISHED
            draft.facebook_post_id = publish_result["fb_post_id"]

            # Create PostInsight record for insights tracking
            if publish_result["fb_post_id"]:
                insight = PostInsight(
                    draft_post_id=draft.id,
                    facebook_post_id=publish_result["fb_post_id"],
                    page_id=draft.page_id,
                )
                session.add(insight)

            await session.commit()
            logger.info(
                "publish_success",
                job_id=job_id,
                fb_post_id=publish_result["fb_post_id"],
                latency_ms=latency_ms,
            )
            return {"status": "published", "fb_post_id": publish_result["fb_post_id"]}

        except httpx.HTTPStatusError as e:
            latency_ms = round((time.perf_counter() - start_time) * 1000)

            # Log the failure
            log = PublishLog(
                job_id=job.id,
                request_payload_json={
                    "page_id": page.page_id,
                    "token": redact_token(page_token),
                },
                response_json={"error": str(e)},
                http_status=e.response.status_code if e.response else None,
                latency_ms=latency_ms,
            )
            session.add(log)

            # Check if it's a token permission error (don't retry)
            if e.response and e.response.status_code in (400, 403):
                error_data = e.response.json() if e.response else {}
                error_code = error_data.get("error", {}).get("code")
                if error_code in (190, 200):  # Token invalid or permissions
                    job.status = JobStatus.FAILED_REQUIRES_REAUTH
                    job.last_error = f"Token/permission error: {str(e)[:500]}"
                    schedule.status = ScheduleStatus.FAILED
                    await session.commit()
                    logger.error("publish_auth_error", job_id=job_id, error=str(e)[:200])
                    return {"status": "failed_requires_reauth"}

            # Transient error — update job and let Celery retry
            job.status = JobStatus.PENDING
            job.last_error = str(e)[:500]

            if job.attempt_count >= job.max_attempts:
                job.status = JobStatus.DEAD_LETTER
                schedule.status = ScheduleStatus.FAILED
                draft.status = DraftStatus.FAILED
                logger.error("publish_dead_letter", job_id=job_id, attempts=job.attempt_count)
            else:
                logger.warning(
                    "publish_retry",
                    job_id=job_id,
                    attempt=job.attempt_count,
                    error=str(e)[:200],
                )

            await session.commit()
            raise  # Re-raise for Celery auto-retry


@celery_app.task(
    name="app.tasks.publish_task.publish_to_facebook",
    base=PublishBaseTask,
    bind=True,
    queue="publish",
)
def publish_to_facebook(self, job_id: int):
    """Celery task: publish a scheduled post to Facebook."""
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(_publish(job_id))
        return result
    except Exception as e:
        logger.error("publish_task_error", job_id=job_id, error=str(e)[:300])
        raise
    finally:
        loop.close()
