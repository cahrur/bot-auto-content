"""Draft Post schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.draft_post import DraftStatus


class DraftPostCreate(BaseModel):
    workspace_id: int
    page_id: int
    message: str = Field(..., min_length=1, max_length=5000)
    link: Optional[str] = Field(None, max_length=2048)
    hashtags: List[str] = Field(default_factory=list)
    assets: List[str] = Field(default_factory=list)


class DraftPostUpdate(BaseModel):
    message: Optional[str] = Field(None, min_length=1, max_length=5000)
    link: Optional[str] = Field(None, max_length=2048)
    hashtags: Optional[List[str]] = None
    assets: Optional[List[str]] = None


class DraftPostResponse(BaseModel):
    id: int
    workspace_id: int
    page_id: int
    status: DraftStatus
    message: str
    link: Optional[str]
    hashtags_json: List[str]
    assets_json: List[str]
    ai_metadata_json: Dict[str, Any]
    dedup_hash: Optional[str]
    created_by: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DraftApproval(BaseModel):
    action: str = Field(..., pattern="^(approve|reject)$")
    reason: Optional[str] = None


class AIGenerateRequest(BaseModel):
    workspace_id: int
    page_id: int
    topic: Optional[str] = None
    num_variants: int = Field(default=2, ge=1, le=5)


class AIGenerateResponse(BaseModel):
    drafts: List[DraftPostResponse]
    ai_metadata: Dict[str, Any]
