"""Facebook Page schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class FacebookPageCreate(BaseModel):
    page_id: str = Field(..., max_length=100)
    page_name: str = Field(..., max_length=255)
    workspace_id: int


class FacebookPageResponse(BaseModel):
    id: int
    page_id: str
    page_name: str
    workspace_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class FacebookOAuthStart(BaseModel):
    """Redirect URL for Facebook OAuth flow."""
    redirect_url: str


class FacebookOAuthCallback(BaseModel):
    """Callback from Facebook OAuth — exchange code for token."""
    code: str
    workspace_id: int
