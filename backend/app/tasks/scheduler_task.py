"""
Scheduler Task — Beat task that checks for pending schedules and dispatches publish jobs.

Runs every 60 seconds via Celery Beat.
"""

import asyncio
from datetime import datetime, timedelta, timezone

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


# ---------------------------------------------------------------------------
# In-Process Loop (backup — runs inside FastAPI process)
# ---------------------------------------------------------------------------

SCHEDULER_CHECK_SECONDS = 60  # check every 60 seconds

async def scheduler_loop():
    """
    Background loop that checks for overdue schedules and publishes them.

    Runs inside FastAPI process as backup for Celery Beat + Worker.
    Creates PublishJob + dispatches via Celery. If Celery dispatch fails,
    publishes directly in-process.
    """
    logger.info("scheduler_loop_started")

    while True:
        try:
            await asyncio.sleep(SCHEDULER_CHECK_SECONDS)
            await _check_and_publish()
        except asyncio.CancelledError:
            logger.info("scheduler_loop_cancelled")
            break
        except Exception as e:
            logger.error("scheduler_loop_error", error=str(e))
            await asyncio.sleep(10)


async def _check_and_publish():
    """Check for overdue schedules and retry stuck queued ones."""
    async with async_session() as session:
        now = datetime.now(timezone.utc)

        # 1. Find overdue schedules (SCHEDULED + past due)
        result = await session.execute(
            select(PostSchedule)
            .where(
                PostSchedule.status == ScheduleStatus.SCHEDULED,
                PostSchedule.publish_at <= now,
            )
            .limit(10)
        )
        overdue = result.scalars().all()

        # 2. Find stuck QUEUED schedules (queued > 5 min ago)
        stuck_threshold = now - timedelta(minutes=5)
        result2 = await session.execute(
            select(PostSchedule)
            .where(
                PostSchedule.status == ScheduleStatus.QUEUED,
                PostSchedule.updated_at <= stuck_threshold,
            )
            .limit(10)
        )
        stuck = result2.scalars().all()

        if not overdue and not stuck:
            return

        if overdue:
            logger.info("scheduler_loop_found_overdue", count=len(overdue))
        if stuck:
            logger.info("scheduler_loop_found_stuck_queued", count=len(stuck))

        # Process overdue: create job + publish
        for schedule in overdue:
            try:
                await _process_overdue_schedule(session, schedule)
            except Exception as e:
                logger.error("scheduler_loop_schedule_error", schedule_id=schedule.id, error=str(e))

        # Process stuck QUEUED: reset failed jobs, retry publish
        for schedule in stuck:
            try:
                await _retry_stuck_schedule(session, schedule)
            except Exception as e:
                logger.error("scheduler_loop_stuck_error", schedule_id=schedule.id, error=str(e))

        await session.commit()


async def _retry_stuck_schedule(session, schedule):
    """Retry a schedule stuck in QUEUED — check its PublishJob and re-publish."""
    # Find the PublishJob for this schedule
    result = await session.execute(
        select(PublishJob).where(PublishJob.schedule_id == schedule.id)
    )
    job = result.scalar_one_or_none()

    if not job:
        # No job created somehow — reset to SCHEDULED so it gets picked up
        schedule.status = ScheduleStatus.SCHEDULED
        logger.info("stuck_schedule_reset", schedule_id=schedule.id, reason="no_job")
        return

    if job.status == JobStatus.COMPLETED:
        # Job actually completed but schedule status wasn't updated
        schedule.status = ScheduleStatus.PUBLISHED
        logger.info("stuck_schedule_fixed", schedule_id=schedule.id, reason="job_completed")
        return

    # Job is PENDING or FAILED — try direct publish
    draft_result = await session.execute(
        select(DraftPost).where(DraftPost.id == schedule.draft_id)
    )
    draft = draft_result.scalar_one_or_none()
    if not draft:
        schedule.status = ScheduleStatus.FAILED
        job.status = JobStatus.FAILED
        return

    page_result = await session.execute(
        select(FacebookPage).where(FacebookPage.id == draft.page_id)
    )
    page = page_result.scalar_one_or_none()
    if not page:
        schedule.status = ScheduleStatus.FAILED
        job.status = JobStatus.FAILED
        return

    logger.info("stuck_schedule_retrying", schedule_id=schedule.id, job_id=job.id)
    await _publish_directly(session, job, draft, page, schedule)


async def _process_overdue_schedule(session, schedule):
    """Process a single overdue schedule: create job + try Celery, fallback to direct publish."""
    # Load draft
    draft_result = await session.execute(
        select(DraftPost).where(DraftPost.id == schedule.draft_id)
    )
    draft = draft_result.scalar_one_or_none()
    if not draft:
        schedule.status = ScheduleStatus.FAILED
        logger.warning("scheduler_loop_draft_not_found", schedule_id=schedule.id)
        return

    # Load page
    page_result = await session.execute(
        select(FacebookPage).where(FacebookPage.id == draft.page_id)
    )
    page = page_result.scalar_one_or_none()
    if not page:
        schedule.status = ScheduleStatus.FAILED
        logger.warning("scheduler_loop_page_not_found", schedule_id=schedule.id)
        return

    # Check idempotency
    idem_key = generate_idempotency_key(
        page.page_id, draft.id, schedule.publish_at.isoformat()
    )
    existing_result = await session.execute(
        select(PublishJob).where(PublishJob.idempotency_key == idem_key)
    )
    existing_job = existing_result.scalar_one_or_none()

    if existing_job:
        if existing_job.status == JobStatus.COMPLETED:
            # Already published — just fix schedule status
            schedule.status = ScheduleStatus.PUBLISHED
            logger.info("scheduler_loop_already_completed", schedule_id=schedule.id)
            return
        # Job exists but PENDING/FAILED — publish directly
        logger.info("scheduler_loop_existing_job_retry", job_id=existing_job.id, status=existing_job.status.value)
        await _publish_directly(session, existing_job, draft, page, schedule)
        return

    # Create new publish job
    job = PublishJob(
        schedule_id=schedule.id,
        idempotency_key=idem_key,
        status=JobStatus.PENDING,
    )
    session.add(job)
    schedule.status = ScheduleStatus.QUEUED
    await session.flush()
    await session.refresh(job)

    # Always publish directly — Celery worker may be down
    logger.info("scheduler_loop_direct_publish", job_id=job.id, draft_id=draft.id)
    await _publish_directly(session, job, draft, page, schedule)


async def _publish_directly(session, job, draft, page, schedule):
    """Fallback: publish directly via Facebook Graph API when Celery is unavailable."""
    import httpx
    from app.models.oauth_token import OAuthToken
    from app.models.post_insight import PostInsight
    from app.models.publish_log import PublishLog
    from app.security import decrypt_token

    # Get page token
    token_result = await session.execute(
        select(OAuthToken).where(OAuthToken.facebook_page_id == page.id)
    )
    token_record = token_result.scalar_one_or_none()
    if not token_record:
        job.status = JobStatus.FAILED
        schedule.status = ScheduleStatus.FAILED
        logger.error("direct_publish_no_token", page_id=page.id)
        return

    page_token = decrypt_token(token_record.encrypted_access_token)

    # Build message
    message = draft.message or ""
    if draft.hashtags_json:
        tags = " ".join(f"#{h}" for h in draft.hashtags_json if h)
        message = f"{message}\n\n{tags}"

    # Post to Facebook
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            payload = {"message": message, "access_token": page_token}
            if draft.link:
                payload["link"] = draft.link

            resp = await client.post(
                f"https://graph.facebook.com/v21.0/{page.page_id}/feed",
                data=payload,
            )
            resp_data = resp.json()
    except Exception as e:
        job.status = JobStatus.FAILED
        schedule.status = ScheduleStatus.FAILED
        logger.error("direct_publish_api_error", error=str(e))
        return

    if resp.status_code == 200 and "id" in resp_data:
        fb_post_id = resp_data["id"]

        # Create publish log
        log = PublishLog(
            job_id=job.id,
            fb_post_id=fb_post_id,
            request_payload_json={"page_id": page.page_id, "message_preview": message[:100]},
            response_json=resp_data,
            http_status=resp.status_code,
            latency_ms=0,
        )
        session.add(log)

        # Update statuses
        job.status = JobStatus.COMPLETED
        schedule.status = ScheduleStatus.PUBLISHED
        draft.status = DraftStatus.PUBLISHED
        draft.facebook_post_id = fb_post_id

        # Create insights record
        insight = PostInsight(
            draft_post_id=draft.id,
            facebook_post_id=fb_post_id,
            page_id=draft.page_id,
        )
        session.add(insight)

        logger.info("direct_publish_success", fb_post_id=fb_post_id, draft_id=draft.id)
    else:
        job.status = JobStatus.FAILED
        schedule.status = ScheduleStatus.FAILED
        logger.error("direct_publish_failed", status=resp.status_code, response=resp_data)
