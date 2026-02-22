"""Content Rules router — CRUD for brand DNA."""

from typing import List

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.content_rule import ContentRule
from app.models.user import User
from app.schemas.content_rule import ContentRuleCreate, ContentRuleResponse, ContentRuleUpdate

router = APIRouter()
logger = structlog.get_logger()


@router.post("/", response_model=ContentRuleResponse, status_code=status.HTTP_201_CREATED)
async def create_rule(
    data: ContentRuleCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a content rule for a workspace."""
    rule = ContentRule(**data.model_dump())
    db.add(rule)
    await db.flush()
    await db.refresh(rule)
    logger.info("content_rule_created", rule_id=rule.id, workspace_id=rule.workspace_id)
    return rule


@router.get("/", response_model=List[ContentRuleResponse])
async def list_rules(
    workspace_id: int = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List content rules for a workspace."""
    result = await db.execute(
        select(ContentRule).where(ContentRule.workspace_id == workspace_id)
    )
    return result.scalars().all()


@router.get("/{rule_id}", response_model=ContentRuleResponse)
async def get_rule(
    rule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific content rule."""
    result = await db.execute(select(ContentRule).where(ContentRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Content rule not found")
    return rule


@router.patch("/{rule_id}", response_model=ContentRuleResponse)
async def update_rule(
    rule_id: int,
    data: ContentRuleUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a content rule."""
    result = await db.execute(select(ContentRule).where(ContentRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Content rule not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(rule, field, value)

    await db.flush()
    await db.refresh(rule)
    logger.info("content_rule_updated", rule_id=rule.id)
    return rule


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule(
    rule_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a content rule."""
    result = await db.execute(select(ContentRule).where(ContentRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Content rule not found")
    await db.delete(rule)
    logger.info("content_rule_deleted", rule_id=rule_id)
