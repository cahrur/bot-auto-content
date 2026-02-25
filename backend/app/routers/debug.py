"""Debug router — manual triggers for scheduler and autopilot (owner only)."""

import traceback
from datetime import datetime, timedelta, timezone

import structlog
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import require_role
from app.models.draft_post import DraftPost, DraftStatus
from app.models.facebook_page import FacebookPage
from app.models.oauth_token import OAuthToken
from app.models.post_schedule import PostSchedule, ScheduleStatus
from app.models.publish_job import PublishJob, JobStatus
from app.models.publish_log import PublishLog
from app.models.post_insight import PostInsight
from app.models.user import UserRole
from app.security import decrypt_token

router = APIRouter()
logger = structlog.get_logger()


@router.post("/trigger-scheduler")
async def trigger_scheduler(
    _user=Depends(require_role(UserRole.OWNER)),
    db: AsyncSession = Depends(get_db),
):
    """Force publish ALL overdue + stuck queued schedules."""
    now = datetime.now(timezone.utc)
    results = {
        "utc_now": now.isoformat(),
        "published": [],
        "failed": [],
        "skipped": [],
    }

    # 1. Get ALL overdue SCHEDULED
    result = await db.execute(
        select(PostSchedule)
        .where(PostSchedule.status == ScheduleStatus.SCHEDULED, PostSchedule.publish_at <= now)
        .limit(20)
    )
    overdue = result.scalars().all()

    # 2. Get ALL stuck QUEUED
    result2 = await db.execute(
        select(PostSchedule).where(PostSchedule.status == ScheduleStatus.QUEUED).limit(20)
    )
    stuck = result2.scalars().all()

    all_schedules = overdue + stuck
    results["total_found"] = len(all_schedules)

    for schedule in all_schedules:
        try:
            pub_result = await _force_publish_one(db, schedule)
            if pub_result.get("success"):
                results["published"].append(pub_result)
            else:
                results["failed"].append(pub_result)
        except Exception as e:
            results["failed"].append({
                "schedule_id": schedule.id,
                "error": str(e),
                "traceback": traceback.format_exc(),
            })

    await db.commit()
    return results


@router.post("/publish-one/{schedule_id}")
async def publish_one(
    schedule_id: int,
    _user=Depends(require_role(UserRole.OWNER)),
    db: AsyncSession = Depends(get_db),
):
    """Force publish a single schedule by ID."""
    result = await db.execute(
        select(PostSchedule).where(PostSchedule.id == schedule_id)
    )
    schedule = result.scalar_one_or_none()
    if not schedule:
        return {"error": "Schedule not found"}

    if schedule.status == ScheduleStatus.PUBLISHED:
        return {"success": True, "steps": ["⏩ Already published"]}

    try:
        pub_result = await _force_publish_one(db, schedule)
        await db.commit()
        return pub_result
    except Exception as e:
        return {"error": str(e), "traceback": traceback.format_exc()}


async def _force_publish_one(db, schedule) -> dict:
    """Force publish one schedule — attempt direct FB API publish."""
    import httpx

    info = {"schedule_id": schedule.id, "draft_id": schedule.draft_id, "steps": []}

    # Load draft
    result = await db.execute(select(DraftPost).where(DraftPost.id == schedule.draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        info["steps"].append("❌ Draft not found")
        schedule.status = ScheduleStatus.FAILED
        return info

    # Skip already published
    if draft.facebook_post_id:
        schedule.status = ScheduleStatus.PUBLISHED
        info["steps"].append(f"⏩ Already published: {draft.facebook_post_id}")
        info["success"] = True
        return info

    info["steps"].append(f"✅ Draft #{draft.id}: {draft.message[:50]}...")

    # Load page
    result = await db.execute(select(FacebookPage).where(FacebookPage.id == draft.page_id))
    page = result.scalar_one_or_none()
    if not page:
        info["steps"].append("❌ Page not found")
        schedule.status = ScheduleStatus.FAILED
        return info
    info["steps"].append(f"✅ Page: {page.page_name}")

    # Load token
    result = await db.execute(
        select(OAuthToken).where(OAuthToken.facebook_page_id == page.id).order_by(OAuthToken.created_at.desc())
    )
    token_record = result.scalar_one_or_none()
    if not token_record:
        info["steps"].append("❌ No token")
        schedule.status = ScheduleStatus.FAILED
        return info

    # Decrypt
    try:
        page_token = decrypt_token(token_record.encrypted_access_token)
    except Exception as e:
        info["steps"].append(f"❌ Decrypt failed: {e}")
        schedule.status = ScheduleStatus.FAILED
        return info

    # Build message
    message = draft.message or ""
    if draft.hashtags_json:
        tags = " ".join(f"#{h}" for h in draft.hashtags_json if h)
        message = f"{message}\n\n{tags}"

    # Post to FB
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
        info["steps"].append(f"❌ HTTP error: {e}")
        schedule.status = ScheduleStatus.FAILED
        return info

    if resp.status_code == 200 and "id" in resp_data:
        fb_post_id = resp_data["id"]
        info["steps"].append(f"✅ Published! {fb_post_id}")
        info["fb_post_id"] = fb_post_id
        info["success"] = True

        # Update schedule + draft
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

        # Create publish log
        log = PublishLog(
            job_id=job.id if job else None,
            fb_post_id=fb_post_id,
            request_payload_json={"page_id": page.page_id, "source": "force_publish"},
            response_json=resp_data,
            http_status=resp.status_code,
            latency_ms=0,
        )
        db.add(log)

        # Create insight
        insight = PostInsight(
            draft_post_id=draft.id,
            facebook_post_id=fb_post_id,
            page_id=draft.page_id,
        )
        db.add(insight)
    else:
        info["steps"].append(f"❌ FB error: {resp.status_code} - {resp_data}")
        info["fb_response"] = resp_data
        schedule.status = ScheduleStatus.FAILED

    return info


@router.post("/fetch-insights")
async def fetch_insights_now(
    _user=Depends(require_role(UserRole.OWNER)),
):
    """Manually trigger fetching insights from Facebook for all published posts."""
    from app.services.scheduler import fetch_all_insights

    try:
        await fetch_all_insights()
        return {"success": True, "message": "Insights fetched from Facebook"}
    except Exception as e:
        return {"success": False, "error": str(e), "traceback": traceback.format_exc()}

