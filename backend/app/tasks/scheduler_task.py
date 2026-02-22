"""
Scheduler Task — Beat task that checks for pending schedules and dispatches publish jobs.

Runs every 60 seconds via Celery Beat.
"""

import asyncio
from datetime import datetime, timezone

import structlog
from sqlalchemy import select, update

from app.celery_app import celery_app
from app.config import get_settings
from app.database import async_session
from app.models.draft_post import DraftPost
from app.models.facebook_page import FacebookPage
from app.models.post_schedule import PostSchedule, ScheduleStatus
from app.models.publish_job import JobStatus, PublishJob
from app.security import generate_idempotency_key

settings = get_settings()
logger = structlog.get_logger()


async def _check_schedules():
    """Async core: query due schedules, create jobs, dispatch publish tasks."""
    async with async_session() as session:
        now = datetime.now(timezone.utc)

        # Find schedules that are due
        result = await session.execute(
            select(PostSchedule)
            .where(
                PostSchedule.status == ScheduleStatus.SCHEDULED,
                PostSchedule.publish_at <= now,
            )
            .limit(50)  # Process max 50 per cycle
        )
        schedules = result.scalars().all()

        if not schedules:
            return 0

        enqueued = 0
        for schedule in schedules:
            # Load draft and page info
            draft_result = await session.execute(
                select(DraftPost).where(DraftPost.id == schedule.draft_id)
            )
            draft = draft_result.scalar_one_or_none()
            if not draft:
                schedule.status = ScheduleStatus.FAILED
                continue

            page_result = await session.execute(
                select(FacebookPage).where(FacebookPage.id == draft.page_id)
            )
            page = page_result.scalar_one_or_none()
            if not page:
                schedule.status = ScheduleStatus.FAILED
                continue

            # Generate idempotency key
            idem_key = generate_idempotency_key(
                page.page_id, draft.id, schedule.publish_at.isoformat()
            )

            # Check for existing job with same key
            existing = await session.execute(
                select(PublishJob).where(PublishJob.idempotency_key == idem_key)
            )
            if existing.scalar_one_or_none():
                logger.warning("duplicate_job_skipped", idempotency_key=idem_key[:16])
                continue

            # Create publish job
            job = PublishJob(
                schedule_id=schedule.id,
                idempotency_key=idem_key,
                status=JobStatus.PENDING,
            )
            session.add(job)

            # Mark schedule as queued
            schedule.status = ScheduleStatus.QUEUED

            await session.flush()
            await session.refresh(job)

            # Dispatch Celery task
            from app.tasks.publish_task import publish_to_facebook

            task = publish_to_facebook.delay(job.id)
            job.celery_task_id = task.id
            enqueued += 1

        await session.commit()
        logger.info("schedules_processed", due=len(schedules), enqueued=enqueued)
        return enqueued


@celery_app.task(name="app.tasks.scheduler_task.check_and_enqueue_schedules")
def check_and_enqueue_schedules():
    """Celery Beat task: check for due schedules and dispatch publish jobs."""
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(_check_schedules())
        return {"enqueued": result}
    finally:
        loop.close()
