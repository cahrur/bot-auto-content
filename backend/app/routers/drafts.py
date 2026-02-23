"""Drafts router — CRUD + AI generation + approve/reject."""

from typing import List

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.models.content_rule import ContentRule
from app.models.draft_post import DraftPost, DraftStatus
from app.models.user import User, UserRole
from app.schemas.draft_post import (
    AIGenerateRequest,
    AIGenerateResponse,
    DraftApproval,
    DraftPostCreate,
    DraftPostResponse,
    DraftPostUpdate,
)
from app.helpers.settings_reader import get_ai_settings
from app.security import generate_dedup_hash
from app.services.ai_service import AIService
from app.services.audit_service import log_action

router = APIRouter()
logger = structlog.get_logger()


@router.post("", response_model=DraftPostResponse, status_code=status.HTTP_201_CREATED)
async def create_draft(
    data: DraftPostCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a draft post manually."""
    draft = DraftPost(
        workspace_id=data.workspace_id,
        page_id=data.page_id,
        message=data.message,
        link=data.link,
        hashtags_json=data.hashtags,
        assets_json=data.assets,
        dedup_hash=generate_dedup_hash(data.message),
        created_by=current_user.id,
    )
    db.add(draft)
    await db.flush()
    await db.refresh(draft)
    logger.info("draft_created", draft_id=draft.id, user_id=current_user.id)
    await log_action(
        db, action="draft.create", resource_type="draft_post",
        resource_id=draft.id, user_id=current_user.id, request=request,
    )
    return draft


@router.post("/generate", response_model=AIGenerateResponse)
async def generate_with_ai(
    data: AIGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate draft posts using AI based on workspace content rules."""
    # Fetch content rules
    result = await db.execute(
        select(ContentRule).where(
            ContentRule.workspace_id == data.workspace_id,
            ContentRule.is_active == True,
        )
    )
    rules = result.scalars().all()
    if not rules:
        raise HTTPException(
            status_code=400,
            detail="No content rules found for this workspace. Create rules first.",
        )

    ai_cfg = await get_ai_settings(db)
    if not ai_cfg["api_key"]:
        raise HTTPException(status_code=400, detail="AI API Key belum dikonfigurasi. Isi di Settings → AI / LLM.")

    ai_service = AIService(
        base_url=ai_cfg["base_url"],
        api_key=ai_cfg["api_key"],
        model=ai_cfg["model"],
    )
    generated = await ai_service.generate_content(
        rules=rules,
        topic=data.topic,
        num_variants=data.num_variants,
    )

    drafts = []
    for variant in generated["variants"]:
        draft = DraftPost(
            workspace_id=data.workspace_id,
            page_id=data.page_id,
            message=variant["message"],
            link=variant.get("link"),
            hashtags_json=variant.get("hashtags", []),
            ai_metadata_json={
                "model": generated["model"],
                "prompt_version": generated["prompt_version"],
                "temperature": generated["temperature"],
                "topic": data.topic,
            },
            dedup_hash=generate_dedup_hash(variant["message"]),
            created_by=current_user.id,
        )
        db.add(draft)
        await db.flush()
        await db.refresh(draft)
        drafts.append(draft)

    logger.info("ai_drafts_generated", count=len(drafts), workspace_id=data.workspace_id)

    return AIGenerateResponse(
        drafts=drafts,
        ai_metadata={
            "model": generated["model"],
            "prompt_version": generated["prompt_version"],
        },
    )


@router.get("", response_model=List[DraftPostResponse])
async def list_drafts(
    workspace_id: int = Query(...),
    status_filter: DraftStatus = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List drafts for a workspace, optionally filtered by status."""
    query = select(DraftPost).where(DraftPost.workspace_id == workspace_id)
    if status_filter:
        query = query.where(DraftPost.status == status_filter)
    query = query.order_by(DraftPost.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{draft_id}", response_model=DraftPostResponse)
async def get_draft(
    draft_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific draft."""
    result = await db.execute(select(DraftPost).where(DraftPost.id == draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    return draft


@router.patch("/{draft_id}", response_model=DraftPostResponse)
async def update_draft(
    draft_id: int,
    data: DraftPostUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a draft post."""
    result = await db.execute(select(DraftPost).where(DraftPost.id == draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    if draft.status not in (DraftStatus.DRAFT, DraftStatus.REJECTED):
        raise HTTPException(status_code=400, detail="Can only edit drafts or rejected posts")

    update_data = data.model_dump(exclude_unset=True)
    if "message" in update_data:
        draft.dedup_hash = generate_dedup_hash(update_data["message"])
    if "hashtags" in update_data:
        draft.hashtags_json = update_data.pop("hashtags")
    if "assets" in update_data:
        draft.assets_json = update_data.pop("assets")

    for field, value in update_data.items():
        setattr(draft, field, value)

    await db.flush()
    await db.refresh(draft)
    logger.info("draft_updated", draft_id=draft_id)
    return draft


@router.post("/{draft_id}/approve", response_model=DraftPostResponse)
async def approve_or_reject(
    draft_id: int,
    data: DraftApproval,
    request: Request,
    current_user: User = Depends(require_role([UserRole.OWNER, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Approve or reject a draft post."""
    result = await db.execute(select(DraftPost).where(DraftPost.id == draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    if draft.status not in (DraftStatus.DRAFT, DraftStatus.PENDING_APPROVAL):
        raise HTTPException(status_code=400, detail="Draft is not in a reviewable state")

    if data.action == "approve":
        draft.status = DraftStatus.APPROVED
    else:
        draft.status = DraftStatus.REJECTED

    await db.flush()
    await db.refresh(draft)
    logger.info("draft_reviewed", draft_id=draft_id, action=data.action, user_id=current_user.id)
    await log_action(
        db, action=f"draft.{data.action}", resource_type="draft_post",
        resource_id=draft_id, user_id=current_user.id, request=request,
        details={"reason": data.reason},
    )
    return draft


@router.delete("/{draft_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_draft(
    draft_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a draft post."""
    result = await db.execute(select(DraftPost).where(DraftPost.id == draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")
    await db.delete(draft)
    await log_action(
        db, action="draft.delete", resource_type="draft_post",
        resource_id=draft_id, user_id=current_user.id, request=request,
    )
    logger.info("draft_deleted", draft_id=draft_id)
