"""Debug router — manual triggers for scheduler and autopilot (owner only)."""

import traceback
from datetime import datetime, timedelta, timezone

import structlog
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import require_role
from app.models.draft_post import DraftPost, DraftStatus
from app.models.facebook_page import FacebookPage
from app.models.oauth_token import OAuthToken
from app.models.post_schedule import PostSchedule, ScheduleStatus
from app.models.publish_job import PublishJob, JobStatus
from app.models.user import UserRole
from app.security import decrypt_token

router = APIRouter()
logger = structlog.get_logger()


@router.post("/trigger-scheduler")
async def trigger_scheduler(
    _user=Depends(require_role(UserRole.OWNER)),
    db: AsyncSession = Depends(get_db),
):
    """Manually trigger the scheduler — shows detailed debug info."""
    now = datetime.now(timezone.utc)
    results = {
        "utc_now": now.isoformat(),
        "overdue_scheduled": [],
        "stuck_queued": [],
        "errors": [],
    }

    # 1. Check overdue SCHEDULED
    result = await db.execute(
        select(PostSchedule)
        .where(
            PostSchedule.status == ScheduleStatus.SCHEDULED,
            PostSchedule.publish_at <= now,
        )
        .limit(20)
    )
    overdue = result.scalars().all()
    for s in overdue:
        results["overdue_scheduled"].append({
            "schedule_id": s.id,
            "draft_id": s.draft_id,
            "publish_at": s.publish_at.isoformat() if s.publish_at else None,
            "status": s.status.value,
        })

    # 2. Check stuck QUEUED
    stuck_threshold = now - timedelta(minutes=5)
    result2 = await db.execute(
        select(PostSchedule)
        .where(
            PostSchedule.status == ScheduleStatus.QUEUED,
        )
        .limit(20)
    )
    stuck = result2.scalars().all()
    for s in stuck:
        # Find associated PublishJob
        job_result = await db.execute(
            select(PublishJob).where(PublishJob.schedule_id == s.id)
        )
        job = job_result.scalar_one_or_none()

        results["stuck_queued"].append({
            "schedule_id": s.id,
            "draft_id": s.draft_id,
            "publish_at": s.publish_at.isoformat() if s.publish_at else None,
            "updated_at": s.updated_at.isoformat() if s.updated_at else None,
            "job_id": job.id if job else None,
            "job_status": job.status.value if job else "no_job",
            "job_error": job.last_error if job else None,
        })

    # 3. Try to publish the first stuck one and return detailed error
    all_schedules = overdue + stuck
    if all_schedules:
        schedule = all_schedules[0]
        try:
            publish_result = await _debug_publish_one(db, schedule)
            results["publish_attempt"] = publish_result
        except Exception as e:
            results["publish_attempt"] = {
                "error": str(e),
                "traceback": traceback.format_exc(),
            }

    return results


async def _debug_publish_one(db, schedule) -> dict:
    """Try to publish one schedule and return detailed results."""
    info = {"schedule_id": schedule.id, "steps": []}

    # Load draft
    result = await db.execute(
        select(DraftPost).where(DraftPost.id == schedule.draft_id)
    )
    draft = result.scalar_one_or_none()
    if not draft:
        info["steps"].append("❌ Draft not found")
        return info
    info["steps"].append(f"✅ Draft #{draft.id} found: {draft.message[:50]}...")

    # Load page
    result = await db.execute(
        select(FacebookPage).where(FacebookPage.id == draft.page_id)
    )
    page = result.scalar_one_or_none()
    if not page:
        info["steps"].append("❌ Facebook page not found")
        return info
    info["steps"].append(f"✅ Page found: {page.page_name} (fb_id: {page.page_id})")

    # Load token
    result = await db.execute(
        select(OAuthToken)
        .where(OAuthToken.facebook_page_id == page.id)
        .order_by(OAuthToken.created_at.desc())
    )
    token_record = result.scalar_one_or_none()
    if not token_record:
        info["steps"].append("❌ No OAuth token found")
        return info
    info["steps"].append(f"✅ Token found (id: {token_record.id}, expired: {token_record.is_expired})")

    # Try decrypt token
    try:
        page_token = decrypt_token(token_record.encrypted_access_token)
        info["steps"].append(f"✅ Token decrypted (length: {len(page_token)})")
    except Exception as e:
        info["steps"].append(f"❌ Token decrypt FAILED: {str(e)}")
        return info

    # Try publish
    import httpx
    message = draft.message or ""
    if draft.hashtags_json:
        tags = " ".join(f"#{h}" for h in draft.hashtags_json if h)
        message = f"{message}\n\n{tags}"

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            payload = {"message": message, "access_token": page_token}
            if draft.link:
                payload["link"] = draft.link

            info["steps"].append(f"🔄 Posting to FB: {page.page_id}/feed...")

            resp = await client.post(
                f"https://graph.facebook.com/v21.0/{page.page_id}/feed",
                data=payload,
            )
            resp_data = resp.json()
            info["fb_response"] = resp_data
            info["fb_status"] = resp.status_code

            if resp.status_code == 200 and "id" in resp_data:
                fb_post_id = resp_data["id"]
                info["steps"].append(f"✅ Published! fb_post_id: {fb_post_id}")

                # Update statuses
                schedule.status = ScheduleStatus.PUBLISHED
                draft.status = DraftStatus.PUBLISHED
                draft.facebook_post_id = fb_post_id

                # Update PublishJob if exists
                job_result = await db.execute(
                    select(PublishJob).where(PublishJob.schedule_id == schedule.id)
                )
                job = job_result.scalar_one_or_none()
                if job:
                    job.status = JobStatus.COMPLETED
            else:
                info["steps"].append(f"❌ FB API error: {resp.status_code} - {resp_data}")
                schedule.status = ScheduleStatus.FAILED

    except Exception as e:
        info["steps"].append(f"❌ HTTP error: {str(e)}")

    return info
