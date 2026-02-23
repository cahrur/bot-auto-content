"""Test Posting router — quick test to verify Facebook posting works."""

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.helpers.settings_reader import get_fb_settings
from app.models.facebook_page import FacebookPage
from app.models.oauth_token import OAuthToken
from app.models.user import User, UserRole
from app.security import decrypt_token
from app.services.facebook_service import FacebookService

router = APIRouter()
logger = structlog.get_logger()


class TestPostRequest(BaseModel):
    page_id: int  # Internal page ID
    message: str


class TestPostResponse(BaseModel):
    success: bool
    fb_post_id: str | None = None
    error: str | None = None


@router.post("/test-post", response_model=TestPostResponse)
async def test_post(
    data: TestPostRequest,
    current_user: User = Depends(require_role([UserRole.OWNER, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Send a test post to Facebook to verify connection works."""
    # Get the Facebook page
    result = await db.execute(select(FacebookPage).where(FacebookPage.id == data.page_id))
    fb_page = result.scalar_one_or_none()
    if not fb_page:
        raise HTTPException(status_code=404, detail="Facebook page not found")

    # Get the latest token
    result = await db.execute(
        select(OAuthToken)
        .where(OAuthToken.facebook_page_id == fb_page.id)
        .order_by(OAuthToken.created_at.desc())
    )
    token_record = result.scalar_one_or_none()
    if not token_record:
        raise HTTPException(status_code=400, detail="No access token found for this page. Reconnect the page.")

    try:
        # Decrypt page token
        page_token = decrypt_token(token_record.encrypted_access_token)

        # Get FB settings
        fb_cfg = await get_fb_settings(db)

        # Create service
        fb = FacebookService(
            app_id=fb_cfg["app_id"],
            app_secret=fb_cfg["app_secret"],
            redirect_uri=fb_cfg["redirect_uri"],
            graph_version=fb_cfg["graph_version"],
        )

        # Publish test post
        result_data = await fb.publish_text_post(
            page_id=fb_page.page_id,
            page_token=page_token,
            message=data.message,
        )

        logger.info("test_post_published", fb_post_id=result_data.get("fb_post_id"), page=fb_page.page_name)

        return TestPostResponse(
            success=True,
            fb_post_id=result_data.get("fb_post_id"),
        )

    except Exception as e:
        logger.error("test_post_failed", error=str(e), page=fb_page.page_name)
        return TestPostResponse(
            success=False,
            error=str(e),
        )
