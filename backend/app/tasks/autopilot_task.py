"""
Auto-Pilot Task — Celery task that auto-generates AI content and schedules.

Flow:
  1. Read autopilot settings from DB
  2. For each workspace with content rules & connected pages:
     - Generate AI drafts via AIService
     - Auto-approve if configured
     - Schedule to next available time slots
  3. Existing scheduler_task → publish_task handles the rest
"""

import asyncio
from datetime import datetime, time, timedelta, timezone

import structlog
from celery import shared_task
from sqlalchemy import select, func

from app.database import async_session
from app.helpers.settings_reader import get_ai_settings, get_app_setting
from app.models.content_rule import ContentRule
from app.models.draft_post import DraftPost, DraftStatus
from app.models.facebook_page import FacebookPage
from app.models.post_schedule import PostSchedule, ScheduleStatus
from app.models.workspace import Workspace
from app.security import generate_dedup_hash
from app.services.ai_service import AIService

logger = structlog.get_logger()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _get_autopilot_settings(db) -> dict:
    """Read all autopilot-related settings from DB."""
    return {
        "enabled": (await get_app_setting(db, "AUTOPILOT_ENABLED", "false")).lower() == "true",
        "interval_hours": int(await get_app_setting(db, "AUTOPILOT_INTERVAL_HOURS", "6")),
        "posts_per_run": int(await get_app_setting(db, "AUTOPILOT_POSTS_PER_RUN", "2")),
        "time_slots": (await get_app_setting(db, "AUTOPILOT_TIME_SLOTS", "09:00,12:00,18:00")),
        "auto_approve": (await get_app_setting(db, "AUTOPILOT_AUTO_APPROVE", "true")).lower() == "true",
    }


def _parse_time_slots(slots_str: str) -> list[time]:
    """Parse comma-separated HH:MM strings into time objects."""
    slots = []
    for s in slots_str.split(","):
        s = s.strip()
        if not s:
            continue
        try:
            h, m = s.split(":")
            slots.append(time(int(h), int(m)))
        except (ValueError, IndexError):
            logger.warning("invalid_time_slot", slot=s)
    return sorted(slots)


async def _count_scheduled_today(db, page_id: int, target_date: datetime) -> int:
    """Count how many posts are already scheduled for a page on a given date."""
    start_of_day = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = start_of_day + timedelta(days=1)

    result = await db.execute(
        select(func.count(PostSchedule.id))
        .join(DraftPost, DraftPost.id == PostSchedule.draft_id)
        .where(DraftPost.page_id == page_id)
        .where(PostSchedule.publish_at >= start_of_day)
        .where(PostSchedule.publish_at < end_of_day)
        .where(PostSchedule.status.in_([
            ScheduleStatus.SCHEDULED,
            ScheduleStatus.QUEUED,
            ScheduleStatus.PUBLISHED,
        ]))
    )
    return result.scalar() or 0


async def _find_next_slots(
    db, page_id: int, time_slots: list[time], max_per_day: int, count: int
) -> list[datetime]:
    """Find the next N available time slots for a page (no duplicates)."""
    now = datetime.now(timezone.utc) + timedelta(hours=7)  # WIB offset
    available = []
    check_date = now.date()

    # Check today and next 3 days for available slots
    for day_offset in range(4):
        target_date = datetime.combine(
            check_date + timedelta(days=day_offset),
            time(0, 0),
            tzinfo=timezone.utc,
        )
        scheduled = await _count_scheduled_today(db, page_id, target_date)

        for slot in time_slots:
            if scheduled >= max_per_day:
                break

            slot_dt = datetime.combine(
                check_date + timedelta(days=day_offset),
                slot,
                tzinfo=timezone(timedelta(hours=7)),  # WIB
            ).astimezone(timezone.utc)

            # Skip past slots
            if slot_dt <= datetime.now(timezone.utc):
                continue

            # Skip if already has a schedule at this exact time
            existing = await db.execute(
                select(func.count(PostSchedule.id))
                .join(DraftPost, DraftPost.id == PostSchedule.draft_id)
                .where(DraftPost.page_id == page_id)
                .where(PostSchedule.publish_at == slot_dt)
                .where(PostSchedule.status.in_([
                    ScheduleStatus.SCHEDULED,
                    ScheduleStatus.QUEUED,
                    ScheduleStatus.PUBLISHED,
                ]))
            )
            if existing.scalar() > 0:
                continue

            available.append(slot_dt)
            scheduled += 1

            if len(available) >= count:
                return available

    return available


# ---------------------------------------------------------------------------
# Core Logic
# ---------------------------------------------------------------------------

async def _run_autopilot():
    """Main autopilot logic — generate AI content and schedule for all workspaces."""
    async with async_session() as db:
        # 1. Check if autopilot is enabled
        cfg = await _get_autopilot_settings(db)
        if not cfg["enabled"]:
            logger.debug("autopilot_disabled")
            return {"status": "disabled"}

        # 2. Get AI settings
        ai_cfg = await get_ai_settings(db)
        if not ai_cfg["api_key"]:
            logger.warning("autopilot_no_ai_key")
            return {"status": "no_ai_key"}

        # 3. Get posting limits
        max_per_day = int(await get_app_setting(db, "MAX_POSTS_PER_PAGE_PER_DAY", "3"))
        time_slots = _parse_time_slots(cfg["time_slots"])
        if not time_slots:
            logger.warning("autopilot_no_time_slots")
            return {"status": "no_time_slots"}

        # 4. Get all workspaces
        result = await db.execute(select(Workspace))
        workspaces = result.scalars().all()

        total_generated = 0
        total_scheduled = 0

        for workspace in workspaces:
            try:
                generated, scheduled = await _process_workspace(
                    db, workspace, ai_cfg, cfg, time_slots, max_per_day
                )
                total_generated += generated
                total_scheduled += scheduled
            except Exception as e:
                logger.error(
                    "autopilot_workspace_error",
                    workspace_id=workspace.id,
                    error=str(e),
                )

        await db.commit()
        logger.info(
            "autopilot_completed",
            generated=total_generated,
            scheduled=total_scheduled,
        )
        return {"generated": total_generated, "scheduled": total_scheduled}


async def _process_workspace(
    db, workspace, ai_cfg: dict, cfg: dict, time_slots, max_per_day: int
) -> tuple[int, int]:
    """Process one workspace: generate AI drafts and schedule them."""
    # Get content rules
    result = await db.execute(
        select(ContentRule).where(
            ContentRule.workspace_id == workspace.id,
            ContentRule.is_active == True,
        )
    )
    rules = result.scalars().all()
    if not rules:
        return 0, 0

    # Get connected pages
    result = await db.execute(
        select(FacebookPage).where(FacebookPage.workspace_id == workspace.id)
    )
    pages = result.scalars().all()
    if not pages:
        return 0, 0

    # AI generate content
    ai = AIService(
        base_url=ai_cfg["base_url"],
        api_key=ai_cfg["api_key"],
        model=ai_cfg["model"],
    )

    generated_count = 0
    scheduled_count = 0

    for page in pages:
        try:
            ai_result = await ai.generate_content(
                rules=rules,
                num_variants=cfg["posts_per_run"],
            )
        except Exception as e:
            logger.error("autopilot_ai_error", page_id=page.id, error=str(e))
            continue

        # Create drafts
        drafts = []
        for variant in ai_result["variants"]:
            status = (
                DraftStatus.APPROVED if cfg["auto_approve"]
                else DraftStatus.PENDING_APPROVAL
            )
            draft = DraftPost(
                workspace_id=workspace.id,
                page_id=page.id,
                message=variant["message"],
                link=variant.get("link"),
                hashtags_json=variant.get("hashtags", []),
                ai_metadata_json={
                    "model": ai_result["model"],
                    "prompt_version": ai_result["prompt_version"],
                    "source": "autopilot",
                },
                dedup_hash=generate_dedup_hash(variant["message"]),
                status=status,
                created_by=workspace.owner_id,
            )
            db.add(draft)
            await db.flush()
            await db.refresh(draft)
            drafts.append(draft)
            generated_count += 1

        # Schedule approved drafts
        if cfg["auto_approve"]:
            slots = await _find_next_slots(
                db, page.id, time_slots, max_per_day, len(drafts)
            )

            for draft, slot in zip(drafts, slots):
                schedule = PostSchedule(
                    draft_id=draft.id,
                    publish_at=slot,
                    timezone="Asia/Jakarta",
                )
                db.add(schedule)
                draft.status = DraftStatus.SCHEDULED
                scheduled_count += 1

        logger.info(
            "autopilot_page_processed",
            workspace_id=workspace.id,
            page_id=page.id,
            generated=len(drafts),
            scheduled=scheduled_count,
        )

    return generated_count, scheduled_count


# ---------------------------------------------------------------------------
# Celery Entry Point
# ---------------------------------------------------------------------------

@shared_task(name="run_autopilot", bind=True, max_retries=1)
def run_autopilot(self):
    """Celery Beat task: auto-generate content and schedule posts."""
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(_run_autopilot())
        return result
    except Exception as e:
        logger.error("autopilot_task_error", error=str(e))
        raise
    finally:
        loop.close()


# ---------------------------------------------------------------------------
# In-Process Loop (backup — runs inside FastAPI process)
# ---------------------------------------------------------------------------

AUTOPILOT_CHECK_SECONDS = 60 * 60  # check every 1 hour

async def autopilot_loop():
    """
    Background loop that runs autopilot periodically.

    Runs inside FastAPI process as backup for Celery Beat.
    Reads AUTOPILOT_INTERVAL_HOURS from DB to determine actual run interval.
    """
    import asyncio as _asyncio

    logger.info("autopilot_loop_started")

    while True:
        try:
            await _asyncio.sleep(AUTOPILOT_CHECK_SECONDS)
            logger.info("autopilot_loop_tick")
            result = await _run_autopilot()
            logger.info("autopilot_loop_result", result=result)
        except _asyncio.CancelledError:
            logger.info("autopilot_loop_cancelled")
            break
        except Exception as e:
            logger.error("autopilot_loop_error", error=str(e))
            await _asyncio.sleep(60)  # wait 1 min on error before retry
