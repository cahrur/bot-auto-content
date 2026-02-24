"""Schedules router — CRUD + schedule a draft for publish."""

from datetime import datetime, timezone
from typing import List

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.draft_post import DraftPost, DraftStatus
from app.models.post_schedule import PostSchedule, ScheduleStatus
from app.models.user import User
from app.schemas.schedule import ScheduleCreate, ScheduleResponse, ScheduleUpdate
from app.services.audit_service import log_action

router = APIRouter()
logger = structlog.get_logger()


@router.post("", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    data: ScheduleCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Schedule a draft for publishing."""
    # Validate draft exists and is in schedulable state
    result = await db.execute(select(DraftPost).where(DraftPost.id == data.draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    if draft.status not in (DraftStatus.DRAFT, DraftStatus.APPROVED):
        raise HTTPException(
            status_code=400,
            detail=f"Draft must be in 'draft' or 'approved' status, currently: {draft.status.value}",
        )

    # Validate publish_at is in the future
    if data.publish_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="publish_at must be in the future")

    schedule = PostSchedule(
        draft_id=data.draft_id,
        publish_at=data.publish_at,
        timezone=data.timezone,
    )
    db.add(schedule)

    # Update draft status
    draft.status = DraftStatus.SCHEDULED

    await db.flush()
    await db.refresh(schedule)
    logger.info("schedule_created", schedule_id=schedule.id, draft_id=data.draft_id)
    await log_action(
        db, action="schedule.create", resource_type="post_schedule",
        resource_id=schedule.id, user_id=current_user.id, request=request,
        details={"draft_id": data.draft_id, "publish_at": data.publish_at.isoformat()},
    )
    return schedule


@router.get("", response_model=List[ScheduleResponse])
async def list_schedules(
    workspace_id: int = Query(None),
    status_filter: ScheduleStatus = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List schedules, optionally filtered by workspace or status."""
    query = select(PostSchedule).order_by(PostSchedule.publish_at.asc())
    if status_filter:
        query = query.where(PostSchedule.status == status_filter)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(
    schedule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific schedule."""
    result = await db.execute(select(PostSchedule).where(PostSchedule.id == schedule_id))
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return schedule


@router.patch("/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(
    schedule_id: int,
    data: ScheduleUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a schedule (reschedule or cancel)."""
    result = await db.execute(select(PostSchedule).where(PostSchedule.id == schedule_id))
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    if schedule.status not in (ScheduleStatus.SCHEDULED, ScheduleStatus.QUEUED):
        raise HTTPException(status_code=400, detail="Can only modify scheduled or queued items")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(schedule, field, value)

    await db.flush()
    await db.refresh(schedule)
    logger.info("schedule_updated", schedule_id=schedule_id)
    return schedule


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_schedule(
    schedule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Cancel a scheduled post."""
    result = await db.execute(select(PostSchedule).where(PostSchedule.id == schedule_id))
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    schedule.status = ScheduleStatus.CANCELLED

    # Revert draft status back to approved
    result = await db.execute(select(DraftPost).where(DraftPost.id == schedule.draft_id))
    draft = result.scalar_one_or_none()
    if draft:
        draft.status = DraftStatus.APPROVED

    await db.flush()
    logger.info("schedule_cancelled", schedule_id=schedule_id)
