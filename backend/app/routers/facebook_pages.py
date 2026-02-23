"""Facebook Pages router — CRUD + OAuth flow."""

from typing import List
from urllib.parse import urlencode

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.helpers.settings_reader import get_fb_settings
from app.models.facebook_page import FacebookPage
from app.models.oauth_token import OAuthToken
from app.models.user import User, UserRole
from app.schemas.facebook_page import FacebookOAuthStart, FacebookPageResponse
from app.security import encrypt_token
from app.services.facebook_service import FacebookService

router = APIRouter()
logger = structlog.get_logger()


@router.get("/oauth/start", response_model=FacebookOAuthStart)
async def start_oauth(
    workspace_id: int = Query(...),
    current_user: User = Depends(require_role([UserRole.OWNER, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Generate Facebook OAuth redirect URL (reads config from DB)."""
    fb_cfg = await get_fb_settings(db)

    if not fb_cfg["app_id"]:
        raise HTTPException(status_code=400, detail="Facebook App ID belum dikonfigurasi. Isi di Settings.")

    params = urlencode({
        "client_id": fb_cfg["app_id"],
        "redirect_uri": fb_cfg["redirect_uri"],
        "scope": "pages_manage_posts,pages_read_engagement,pages_show_list,business_management",
        "state": str(workspace_id),
        "response_type": "code",
    })
    redirect_url = f"https://www.facebook.com/{fb_cfg['graph_version']}/dialog/oauth?{params}"
    return FacebookOAuthStart(redirect_url=redirect_url)


@router.get("/callback")
async def oauth_callback(
    code: str = Query(...),
    state: str = Query(""),
    db: AsyncSession = Depends(get_db),
):
    """Facebook OAuth callback — exchange code for page tokens, create pages."""
    workspace_id = int(state) if state else None
    if not workspace_id:
        raise HTTPException(status_code=400, detail="Missing workspace_id in state")

    fb_cfg = await get_fb_settings(db)
    fb = FacebookService(
        app_id=fb_cfg["app_id"],
        app_secret=fb_cfg["app_secret"],
        redirect_uri=fb_cfg["redirect_uri"],
        graph_version=fb_cfg["graph_version"],
    )

    # Exchange code for user access token
    user_token = await fb.exchange_code_for_token(code)
    logger.info("fb_oauth_token_obtained", token_length=len(user_token))

    # Get user's pages
    pages = await fb.get_user_pages(user_token)
    logger.info("fb_pages_response", pages_count=len(pages), pages_raw=pages)
    created_pages = []

    for page_data in pages:
        # Check if page already exists
        result = await db.execute(
            select(FacebookPage).where(FacebookPage.page_id == page_data["id"])
        )
        existing = result.scalar_one_or_none()

        if existing:
            page = existing
        else:
            page = FacebookPage(
                page_id=page_data["id"],
                page_name=page_data["name"],
                workspace_id=workspace_id,
            )
            db.add(page)
            await db.flush()
            await db.refresh(page)

        # Store encrypted page token
        encrypted = encrypt_token(page_data["access_token"])
        token = OAuthToken(
            facebook_page_id=page.id,
            encrypted_access_token=encrypted,
            scopes="pages_manage_posts,pages_read_engagement",
        )
        db.add(token)
        created_pages.append(page)

    logger.info("facebook_pages_connected", count=len(created_pages), workspace_id=workspace_id)
    return {"status": "ok", "pages_connected": len(created_pages)}


@router.get("/pages", response_model=List[FacebookPageResponse])
async def list_pages(
    workspace_id: int = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all Facebook pages for a workspace."""
    result = await db.execute(
        select(FacebookPage)
        .where(FacebookPage.workspace_id == workspace_id)
        .order_by(FacebookPage.created_at.desc())
    )
    return result.scalars().all()


@router.delete("/pages/{page_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_page(
    page_id: int,
    current_user: User = Depends(require_role([UserRole.OWNER, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Remove a Facebook page connection."""
    result = await db.execute(select(FacebookPage).where(FacebookPage.id == page_id))
    page = result.scalar_one_or_none()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    await db.delete(page)
    logger.info("facebook_page_deleted", page_id=page_id)
