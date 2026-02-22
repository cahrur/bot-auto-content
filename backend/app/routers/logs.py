"""Logs router — publish logs + audit logs (read-only)."""

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.models.audit_log import AuditLog
from app.models.publish_job import PublishJob
from app.models.publish_log import PublishLog
from app.models.user import User, UserRole
from app.schemas.logs import AuditLogResponse, PublishJobResponse, PublishLogResponse

router = APIRouter()


@router.get("/publish-jobs", response_model=List[PublishJobResponse])
async def list_publish_jobs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List publish jobs with pagination."""
    result = await db.execute(
        select(PublishJob)
        .order_by(PublishJob.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()


@router.get("/publish-logs", response_model=List[PublishLogResponse])
async def list_publish_logs(
    job_id: int = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List publish logs, optionally filtered by job ID."""
    query = select(PublishLog).order_by(PublishLog.created_at.desc()).limit(limit).offset(offset)
    if job_id:
        query = query.where(PublishLog.job_id == job_id)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/audit", response_model=List[AuditLogResponse])
async def list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_role([UserRole.OWNER, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """List audit logs (owner/admin only)."""
    result = await db.execute(
        select(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()
